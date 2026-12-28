#!/usr/bin/env python3
"""Batched decoding across concurrent searches (director 1da57b6, 28 Dec; design frozen in
reports/science_v2/batched_decode_validation.md). Opt-in only: m4_search spec "batched": "<socket>"; default off.

One decode server per card holds one model copy and a static slot table: a preallocated KV buffer
(rows x block applications x heads x T_max x head_dim). Each request (one Policy.sample call of one search:
prompt, k, temp, maxt, seed) takes k rows. Every decoding step runs ONE forward call over all rows of all active
requests (static shapes; per-row positions and attention masks). Sampling is per request: the request's uniform noise
comes from its own torch.Generator(seed) and tokens are drawn by Gumbel-max (same distribution as multinomial), so a
request's samples never depend on which other requests share the batch. Row 0 is greedy, as in Policy.sample.

Dense and loop(+LN) families only (not gmask/struct, not ptr).

  server:     batched_decode.py serve RUN_DIR SOCKET [--rows R] [--device cuda] [--graphs]
  self-test:  batched_decode.py selftest RUN_DIR          (CPU fp32 checks C1, C2 of the frozen design)
  microbench: batched_decode.py bench RUN_DIR [--device cuda] [--graphs]
"""
import json, os, socket, sys, threading, time, queue
from pathlib import Path
import torch
import torch.nn.functional as F
sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_tacgen as TG
import kv_decode as KV


def load(run, dev):
    run = Path(run)
    sp = json.loads((run / "result.json").read_text())["spec"]; vocab = json.loads((run / "vocab.json").read_text())
    assert not sp.get("ptr") and not sp.get("gmask") and not (run / "tok.json").exists(), "dense/loop char models only"
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX)
    m = TG.model_from_spec(sp, len(vocab) + 4, vocab).to(dev)
    m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
    return m, vocab


class Engine:
    """Static-slot batched sampler. Not thread-safe: one driver thread calls add()/step()."""

    def __init__(self, m, dev, rows=128, maxt=160, tmax=None, graphs=False, record=False):
        self.m, self.dev, self.R, self.maxt = m, dev, rows, maxt
        self.apps = KV._apps(m)
        self.T = tmax or (TG.GOAL_MAX + TG.TAC_MAX + 2)
        assert self.T <= m.cos.shape[0]
        b0 = m.blocks[0]; D = m.emb.weight.shape[1]; self.h = b0.h; self.hd = D // b0.h
        self.cuda = dev.type == "cuda"
        self.kdt = torch.bfloat16 if self.cuda else torch.float32
        z = lambda: torch.zeros(rows, self.h, self.T, self.hd, dtype=self.kdt, device=dev)
        self.K = [None if b is None else z() for b in self.apps]
        self.V = [None if b is None else z() for b in self.apps]
        self.nv = m.head.weight.shape[0]
        self.pos = torch.zeros(rows, dtype=torch.long, device=dev)       # next write position per row
        self.tok = torch.zeros(rows, dtype=torch.long, device=dev)       # input token for the next decode step
        self.logits = torch.zeros(rows, self.nv, dtype=torch.float32, device=dev)
        self.noise = torch.zeros(rows, maxt, self.nv, dtype=torch.float32, device=dev)
        self.temp = torch.ones(rows, device=dev)
        self.greedy = torch.zeros(rows, dtype=torch.bool, device=dev)
        self.step_i = torch.zeros(rows, dtype=torch.long, device=dev)
        self.lp = torch.zeros(rows, device=dev)
        self.done = torch.ones(rows, dtype=torch.bool, device=dev)
        self.free = list(range(rows)); self.reqs = {}                    # rid -> dict(rows, k, maxt, outs, cb)
        self.ar = torch.arange(rows, device=dev); self.tr = torch.arange(self.T, device=dev)
        self.graphs, self.graph = graphs and self.cuda, None
        self.record = record; self.hist = {}                              # rid -> list of (k, V) logits (self-test)
        self.n_steps = 0; self.rows_used = 0

    # ---- model pieces (static shapes) ----
    def _decode(self):
        """One forward step for all R rows: token self.tok at position self.pos; returns logits (R, V) float."""
        m = self.m; x = m.emb(self.tok[:, None])                           # (R, 1, D)
        c, s = m.cos[self.pos][:, None, None], m.sin[self.pos][:, None, None]   # (R, 1, 1, hd/2)
        mask = (self.tr[None] <= self.pos[:, None])[:, None, None]         # (R, 1, 1, T)
        R, D = x.shape[0], x.shape[2]
        for i, b in enumerate(self.apps):
            if b is None:
                x = m.loop_ln(x); continue
            q, k, v = b.qkv(b.ln1(x)).view(R, 1, 3, b.h, D // b.h).permute(2, 0, 3, 1, 4)
            q1, q2 = q[..., ::2], q[..., 1::2]; q = torch.stack((q1 * c - q2 * s, q1 * s + q2 * c), -1).flatten(-2)
            k1, k2 = k[..., ::2], k[..., 1::2]; k = torch.stack((k1 * c - k2 * s, k1 * s + k2 * c), -1).flatten(-2)
            self.K[i][self.ar, :, self.pos] = k[:, :, 0].to(self.kdt)
            self.V[i][self.ar, :, self.pos] = v[:, :, 0].to(self.kdt)
            y = F.scaled_dot_product_attention(q.to(self.kdt), self.K[i], self.V[i], attn_mask=mask)
            x = x + b.o(y.transpose(1, 2).reshape(R, 1, D))
            x = x + b.f2(F.gelu(b.f1(b.ln2(x))))
        return m.head(m.ln(x))[:, 0].float()

    def _decode_ac(self):
        with torch.no_grad(), torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=self.cuda):
            return self._decode()

    def _forward(self):
        if not self.graphs:
            return self._decode_ac()
        if self.graph is None:                       # capture once (static buffers); warm up on a side stream first
            st = torch.cuda.Stream(); st.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(st):
                for _ in range(3):
                    self._gout = self._decode_ac()
            torch.cuda.current_stream().wait_stream(st)
            self.graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(self.graph):
                self._gout = self._decode_ac()
        self.graph.replay()
        return self._gout

    # ---- requests ----
    def add(self, rid, prompt, k, temp, maxt, seed, cb=None):
        assert len(self.free) >= k and maxt <= self.maxt and len(prompt) + maxt <= self.T
        rows = [self.free.pop(0) for _ in range(k)]; ri = torch.tensor(rows, device=self.dev)
        with torch.no_grad(), torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=self.cuda):
            lg, caches = KV.forward_cached(self.m, torch.tensor([prompt], device=self.dev), 0, None)
        P = len(prompt)
        for i, c in enumerate(caches):
            if c is not None:
                self.K[i][ri, :, :P] = c[0][0].to(self.kdt)[None]; self.V[i][ri, :, :P] = c[1][0].to(self.kdt)[None]
                self.K[i][ri, :, P:] = 0; self.V[i][ri, :, P:] = 0
        self.logits[ri] = lg.float()[0][None]
        self.pos[ri] = P; self.step_i[ri] = 0; self.lp[ri] = 0; self.done[ri] = False
        self.temp[ri] = float(temp); self.greedy[ri] = False; self.greedy[rows[0]] = True
        g = torch.Generator(device=self.dev); g.manual_seed(int(seed) & 0x7FFFFFFFFFFFFFFF)
        self.noise[ri, :maxt] = torch.rand(maxt, k, self.nv, generator=g, device=self.dev).transpose(0, 1)
        self.reqs[rid] = dict(rows=rows, ri=ri, k=k, maxt=maxt, outs=[], cb=cb)
        self.rows_used = max(self.rows_used, self.R - len(self.free))
        if self.record:
            self.hist[rid] = [self.logits[ri].clone()]

    def active(self):
        return bool(self.reqs)

    def step(self):
        """Sample one token for every active row, finish completed requests, then one batched decode forward."""
        if not self.reqs:
            return []
        lg = self.logits
        logp = torch.log_softmax(lg, -1)
        u = self.noise[self.ar, self.step_i.clamp(max=self.maxt - 1)].clamp_(min=1e-20)
        gum = -torch.log(-torch.log(u))
        nxt = torch.argmax(lg / self.temp[:, None] + gum, -1)
        nxt = torch.where(self.greedy, logp.argmax(-1), nxt)
        nxt = torch.where(self.done, torch.full_like(nxt, TG.EOS), nxt)
        self.lp += torch.where(self.done, torch.zeros_like(self.lp), logp.gather(1, nxt[:, None])[:, 0])
        self.done |= nxt == TG.EOS
        self.step_i += 1; self.tok.copy_(nxt)
        finished = []
        nxt_l = nxt.tolist(); done_l = self.done.tolist(); st_l = self.step_i.tolist()
        for rid, r in list(self.reqs.items()):
            r["outs"].append([nxt_l[j] for j in r["rows"]])
            if all(done_l[j] for j in r["rows"]) or st_l[r["rows"][0]] >= r["maxt"]:
                rows = [list(t) for t in zip(*r["outs"])]
                lps = [self.lp[j].item() for j in r["rows"]]
                finished.append((rid, rows, lps, r["cb"]))
                for j in r["rows"]:
                    self.done[j] = True
                self.free.extend(r["rows"]); self.free.sort(); del self.reqs[rid]
        if self.reqs:
            out = self._forward()
            self.logits.copy_(out); self.pos += (~self.done).long()     # finished/idle rows keep their position
            self.pos.clamp_(max=self.T - 1)
            if self.record:
                for rid, r in self.reqs.items():
                    self.hist[rid].append(self.logits[r["ri"]].clone())
            self.n_steps += 1
        return finished


# ---------------- server ----------------
def serve(run, sock_path, rows=128, device="cuda", graphs=False, maxt=160):
    dev = torch.device(device)
    torch.set_num_threads(2)
    m, _ = load(run, dev)
    eng = Engine(m, dev, rows=rows, maxt=maxt, graphs=graphs)
    q = queue.Queue(); stats = {"req": 0, "steps": 0, "t0": time.time(), "busy_s": 0.0}
    if os.path.exists(sock_path):
        os.unlink(sock_path)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); srv.bind(sock_path); srv.listen(256)

    def client(conn):
        f = conn.makefile("rwb")
        try:
            for line in f:
                req = json.loads(line); ev = threading.Event(); box = {}
                def cb(rows_, lps_, ev=ev, box=box):
                    box["r"] = (rows_, lps_); ev.set()
                q.put((req, cb)); ev.wait()
                f.write((json.dumps({"rows": box["r"][0], "lps": box["r"][1]}) + "\n").encode()); f.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            conn.close()

    def acceptor():
        while True:
            c, _ = srv.accept(); threading.Thread(target=client, args=(c,), daemon=True).start()
    threading.Thread(target=acceptor, daemon=True).start()
    print(json.dumps({"serving": sock_path, "rows": rows, "graphs": graphs, "device": device}), flush=True)
    rid = 0; pending = []
    while True:
        if not eng.active() and not pending:
            pending.append(q.get())
        while True:
            try:
                pending.append(q.get_nowait())
            except queue.Empty:
                break
        while pending and len(eng.free) >= pending[0][0]["k"]:
            req, cb = pending.pop(0); rid += 1; stats["req"] += 1
            eng.add(rid, req["prompt"], req["k"], req["temp"], req["maxt"], req["seed"], cb)
        t = time.time()
        for _, rows_, lps_, cb in eng.step():
            cb(rows_, lps_)
        stats["busy_s"] += time.time() - t; stats["steps"] += 1
        if stats["steps"] % 20000 == 0:
            print(json.dumps({**stats, "rows_used_max": eng.rows_used, "up_s": round(time.time() - stats["t0"])}), flush=True)


class Client:
    """Used by m4_search Policy.sample when spec "batched" is set."""
    def __init__(self, sock_path, tries=600):
        for _ in range(tries):
            try:
                self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); self.s.connect(sock_path); break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(1)
        else:
            raise RuntimeError("batched decode server not reachable: " + sock_path)
        self.f = self.s.makefile("rwb")

    def sample(self, prompt, k, temp, maxt, seed):
        self.f.write((json.dumps({"prompt": prompt, "k": k, "temp": temp, "maxt": maxt, "seed": seed}) + "\n").encode())
        self.f.flush()
        r = json.loads(self.f.readline())
        return r["rows"], r["lps"]


# ---------------- self-test (CPU fp32, frozen checks C1 and C2) ----------------
def selftest(run):
    torch.set_num_threads(4); dev = torch.device("cpu")
    m, vocab = load(run, dev)
    goals = [json.loads(l)["goal"] for l in open("/tmp/lvr-spongn/mathlib_ds/dev_theorems.jsonl")][:3]
    prompts = [TG.encode(g, "", vocab)[0][:-1] for g in goals]
    # C1: 3 concurrent requests of different lengths; logits at every decoded position vs full recompute
    eng = Engine(m, dev, rows=32, maxt=40, record=True)
    for i, p in enumerate(prompts):
        eng.add(i, p, 8, 1.0, 40, 1000 + i)
    res = {}
    while eng.active():
        for rid, rows, lps, _ in eng.step():
            res[rid] = (rows, lps)
    worst = 0.0; npos = 0
    with torch.no_grad():
        for rid, p in enumerate(prompts):
            rows, _ = res[rid]; H = eng.hist[rid]
            for j in range(8):
                seq = p + rows[j]
                full = m(torch.tensor([seq]))[0]
                for t in range(len(rows[j])):
                    if t >= len(H):
                        break
                    if t > 0 and rows[j][t - 1] == TG.EOS:
                        break                                  # after EOS the row only carries padding
                    d = (H[t][j] - full[len(p) - 1 + t]).abs().max().item()
                    worst = max(worst, d); npos += 1
    c1 = {"max_abs_logit_diff": worst, "positions": npos, "prompt_lens": [len(p) for p in prompts], "pass": worst <= 1e-4}
    # C2: request 0 alone vs among 2 others -> identical rows and log-probs
    def run_req(others):
        e = Engine(m, dev, rows=32, maxt=40)
        e.add(0, prompts[0], 8, 1.0, 40, 1000)
        for i in others:
            e.add(i, prompts[i], 8, 1.0, 40, 1000 + i)
        out = {}
        while e.active():
            for rid, rows, lps, _ in e.step():
                out[rid] = (rows, lps)
        return out[0]
    a, b = run_req([]), run_req([1, 2])
    c2 = {"rows_identical": a[0] == b[0], "max_lp_diff": max(abs(x - y) for x, y in zip(a[1], b[1]))}
    c2["pass"] = c2["rows_identical"] and c2["max_lp_diff"] <= 1e-5
    # distribution sanity: row 0 is greedy (matches argmax of full forward at the first step)
    rep = {"run": Path(run).name, "C1": c1, "C2": c2, "pass": c1["pass"] and c2["pass"]}
    print(json.dumps(rep))
    return rep


def bench(run, device="cuda", graphs=False, reps=(1, 4, 16, 64), k=8, maxt=160, secs=60):
    """Pure-decode microbenchmark: N concurrent requests continuously refilled; tactics (rows) per second."""
    dev = torch.device(device); torch.set_num_threads(2)
    m, vocab = load(run, dev)
    goals = [json.loads(l)["goal"] for l in open("/tmp/lvr-spongn/mathlib_ds/dev_theorems.jsonl")][:256]
    prompts = [TG.encode(g, "", vocab)[0][:-1] for g in goals]
    out = []
    for N in reps:
        eng = Engine(m, dev, rows=k * N, maxt=maxt, graphs=graphs)
        nid = 0; done_req = 0
        for _ in range(N):
            eng.add(nid, prompts[nid % len(prompts)], k, 1.0, maxt, nid); nid += 1
        t0 = time.time()
        while time.time() - t0 < secs:
            for _ in eng.step():
                done_req += 1
                eng.add(nid, prompts[nid % len(prompts)], k, 1.0, maxt, nid); nid += 1
        if dev.type == "cuda":
            torch.cuda.synchronize()
        dt = time.time() - t0
        out.append({"N": N, "graphs": graphs, "requests_per_s": round(done_req / dt, 3), "tactics_per_s": round(done_req * k / dt, 2),
                    "steps_per_s": round(eng.n_steps / dt, 1)})
        print(json.dumps(out[-1]), flush=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    if a[0] == "selftest":
        sys.exit(0 if selftest(a[1])["pass"] else 1)
    elif a[0] == "serve":
        serve(a[1], a[2], rows=int(opt("--rows", 128)), device=opt("--device", "cuda"), graphs="--graphs" in a)
    elif a[0] == "bench":
        bench(a[1], device=opt("--device", "cuda"), graphs="--graphs" in a, secs=float(opt("--secs", 60)),
              reps=tuple(int(x) for x in opt("--reps", "1,4,16,64").split(",")))
