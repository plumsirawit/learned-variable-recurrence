#!/usr/bin/env python3
"""v2-D2 runner: goal-conditioned equational rewriting in the positive braid monoid B+_4 (lvr/bench_v2d2.py).

Input: [CLS] u t with RoPE positions 0, 1..n, 1..n (u and t aligned) plus a segment embedding.
Arms (spec "arm" = <head>-<body>):
  head P  policy: logits over the 2n actions (pointer: 2 per u-position) + HALT (CLS); the environment
          applies the chosen action (illegal action = failure).
  head W  writer (LVR proper): the network writes the whole next word itself (3-way token logits per
          u-position) and a HALT bit (CLS). The proposed word must be a single legal rewrite of u, else failure.
  body S<B> untied stack; L<T> encoder + 2-block core x T + decoder (as D1).
Supervision (imitation): u at exact distance d ~ U{0..dmax} from t; target = the canonical optimal move (lowest
action index); d = 0 -> HALT. Both heads get the same target information.
Evaluation per (n, d): act (first decision optimal), solve (halts at t within 2d + 4 steps), opt (halts at t in
exactly d steps). Dev: Random(4242 + 100 n + d), 256 items; test: Random(TEST_SEED * 1000 + 100 n + d), n_test.
Usage: train_v2d2.py '<json spec>' spec: name, seed, arm, steps, [nmin=8, nmax=12, dmax=6, device=cpu|cuda,
       vram_frac=0.45, threads=8, bs=256, eval=[[n, d], ...], T_test, n_test, eval_every]"""
import json
import os
import random
import sys
import time
from pathlib import Path

SPEC = json.loads(sys.argv[1])
if SPEC.get("device", "cpu") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""          # CPU jobs must not create a CUDA context (shared GPU)
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import bench_v2d2 as B  # noqa: E402
from lvr import models as M  # noqa: E402

G = B.K - 1                                          # generators 1..G; tokens: 0 = CLS, 1..G
TEST_SEED, N_TEST = 20261216, 500
ROOT = Path("/tmp/lvr-spongn")
EVAL = [[12, 2], [12, 4], [12, 6], [12, 8], [12, 10], [12, 12], [12, 16], [16, 4], [16, 6], [20, 4], [20, 6]]


class Net(nn.Module):
    def __init__(self, arm, d=192, h=6, ffn=880):
        super().__init__()
        M.POS_MODE = "rope"
        M.SEQ_LEN = max(M.SEQ_LEN, 64)
        self.head_kind, body = arm.split("-")
        self.loop = body.startswith("L")
        nb = 4 if self.loop else int(body[1:])
        self.T = int(body[1:]) if self.loop else None
        self.emb = nn.Embedding(G + 1, d)
        self.seg = nn.Embedding(3, d)
        for e in (self.emb, self.seg):
            nn.init.trunc_normal_(e.weight, std=0.02)
        self.blocks = nn.ModuleList(M.Block(d, h, ffn) for _ in range(nb))
        self.ln = nn.LayerNorm(d)
        self.tok = nn.Linear(d, 2 if self.head_kind == "P" else G)
        self.halt = nn.Linear(d, 1)

    def body(self, x, n, T=None):
        dev = x.device
        pos = torch.cat([torch.zeros(1, dtype=torch.long), torch.arange(1, n + 1), torch.arange(1, n + 1)]).to(dev)
        seg = torch.cat([torch.zeros(1, dtype=torch.long), torch.ones(n, dtype=torch.long),
                         torch.full((n,), 2, dtype=torch.long)]).to(dev)
        for b in self.blocks:
            b.pos_ids = pos
        z = self.emb(x) + self.seg(seg)[None]
        if self.loop:
            enc, c1, c2, dec = self.blocks
            z = enc(z, None)
            for _ in range(T or self.T):
                z = c2(c1(z, None), None)
            z = dec(z, None)
        else:
            for b in self.blocks:
                z = b(z, None)
        return self.ln(z)

    def forward(self, x, n, T=None):
        z = self.body(x, n, T)
        tok = self.tok(z[:, 1:n + 1])                 # [B, n, 2] (P) or [B, n, G] (W)
        halt = self.halt(z[:, 0])                     # [B, 1]
        if self.head_kind == "P":
            return torch.cat([tok.reshape(len(x), 2 * n), halt], -1)   # 2n actions + HALT
        return tok, halt[:, 0]

    def block_apps(self, T=None):
        return 2 + 2 * (T or self.T) if self.loop else len(self.blocks)


def main():
    spec = SPEC
    seed, steps, arm = spec["seed"], spec.get("steps", 3000), spec["arm"]
    nmin, nmax, dmax, bs = spec.get("nmin", 8), spec.get("nmax", 12), spec.get("dmax", 6), spec.get("bs", 256)
    dev = torch.device(spec.get("device", "cpu"))
    torch.set_num_threads(spec.get("threads", 8))
    if dev.type == "cuda":
        torch.cuda.set_per_process_memory_fraction(spec.get("vram_frac", 0.45), 0)
    torch.manual_seed(seed); rng = random.Random(seed)
    out = ROOT / "runs_v2d" / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    m = Net(arm).to(dev)
    P = m.head_kind == "P"
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
    n_params = sum(p.numel() for p in m.parameters())

    def enc(us, ts):
        return torch.tensor([[0] + list(u) + list(t) for u, t in zip(us, ts)], device=dev)

    def batch():
        n = rng.randint(nmin, nmax)
        us, ts, acts, nxt = [], [], [], []
        while len(us) < bs:
            t = B.rand_word(rng, n)
            dist = B.bfs(t, dmax)
            by = {}
            for w, dd in dist.items():
                by.setdefault(dd, []).append(w)
            for _ in range(32):                       # 32 states per goal, d uniform over what the class offers
                d = rng.randint(0, dmax)
                if d not in by:
                    continue
                u = rng.choice(by[d])
                if d == 0:
                    a, v = 2 * n, u
                else:
                    a, v = B.optimal(u, dist)[0]
                us.append(u); ts.append(t); acts.append(a); nxt.append(v)
        us, ts, acts, nxt = us[:bs], ts[:bs], acts[:bs], nxt[:bs]
        return n, enc(us, ts), torch.tensor(acts, device=dev), torch.tensor(nxt, device=dev) - 1

    def loss_fn(n, x, acts, nxt):
        if P:
            return F.cross_entropy(m(x, n), acts)
        tok, halt = m(x, n)
        hl = (acts == 2 * n).float()
        return F.cross_entropy(tok.reshape(-1, G), nxt.reshape(-1)) + F.binary_cross_entropy_with_logits(halt, hl)

    @torch.no_grad()
    def step(us, ts, n, T=None):
        """One decision for each (u, t): returns the next word, 'HALT' or None (illegal)."""
        x = enc(us, ts)
        if P:
            a = m(x, n, T).argmax(-1).tolist()
            return ["HALT" if ai == 2 * n else B.apply(u, ai) for u, ai in zip(us, a)]
        tok, halt = m(x, n, T)
        words = (tok.argmax(-1) + 1).tolist()
        res = []
        for u, w, h in zip(us, words, (halt > 0).tolist()):
            if h:
                res.append("HALT")
            else:
                w = tuple(w)
                res.append(w if any(v == w for _, v in B.moves(u)) else None)
        return res

    def make_set(er, n, d, cnt):
        items = []
        while len(items) < cnt:
            r = B.sample_pair(er, n, d)
            if r is not None:
                items.append(r)
        return items

    cache = {}

    @torch.no_grad()
    def evaluate(n, d, er_seed, cnt, T=None):
        key = (n, d, er_seed, cnt)
        if key not in cache:
            cache[key] = make_set(random.Random(er_seed), n, d, cnt)
        items = cache[key]
        us = [u for u, _, _ in items]; ts = [t for _, t, _ in items]
        first = step(us, ts, n, T)
        act = 0
        for (u, t, dist), r in zip(items, first):
            if d == 0:
                act += r == "HALT"
            elif r not in (None, "HALT"):
                act += dist.get(r, d + 1) == d - 1
        cur, done = list(us), [None] * cnt
        for s in range(2 * d + 5):
            live = [i for i in range(cnt) if done[i] is None]
            if not live:
                break
            nx = step([cur[i] for i in live], [ts[i] for i in live], n, T)
            for i, r in zip(live, nx):
                if r == "HALT":
                    done[i] = s if cur[i] == ts[i] else -1
                elif r is None:
                    done[i] = -1
                else:
                    cur[i] = r
        return {"act": act / cnt, "solve": float(np.mean([x_ is not None and x_ >= 0 for x_ in done])),
                "opt": float(np.mean([x_ == d for x_ in done]))}

    def run_eval(seed_fn, cnt, tag):
        res = {}
        for T in [None] + [t for t in spec.get("T_test", []) if m.loop]:
            sfx = "" if T is None else f"_T{T}"
            for n, d in spec.get("eval", EVAL):
                t1 = time.time()
                r = evaluate(n, d, seed_fn(n, d), cnt, T)
                for k_, v_ in r.items():
                    res[f"{tag}_n{n}d{d}{sfx}_{k_}"] = round(v_, 4)
                res[f"{tag}_n{n}d{d}{sfx}_ms_per_item"] = round(1000 * (time.time() - t1) / cnt, 3)
        return res

    log = open(out / "log.jsonl", "w"); t0 = time.time(); t_data = 0.0
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = 1e-3 * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * st / steps)))
        td = time.time(); bt = batch(); t_data += time.time() - td
        loss = loss_fn(*bt)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % spec.get("eval_every", 500) == 0 or st == steps:
            m.eval()
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "s": round(time.time() - t0),
                   "data_s": round(t_data)}
            rec.update(run_eval(lambda n, d: 4242 + 100 * n + d, 256, "dev"))
            m.train()
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    train_s = round(time.time() - t0)
    torch.save(m.state_dict(), out / "weights.pt")
    m.eval()
    test = run_eval(lambda n, d: TEST_SEED * 1000 + 100 * n + d, spec.get("n_test", N_TEST), "test")
    (out / "result.json").write_text(json.dumps({"spec": spec, "final_dev": rec, "test": test, "n_params": n_params,
                                                 "block_apps": m.block_apps(), "train_s": train_s,
                                                 "device": str(dev)}, indent=1))
    print(json.dumps(test), flush=True)


if __name__ == "__main__":
    main()
