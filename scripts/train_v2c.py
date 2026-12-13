#!/usr/bin/env python3
"""v2-C PILOT runner (pipeline check only until the v2-C preregistration is frozen): C-ADD with a learned
rewrite step, iterated to a fixed point.

State = token row: [phase] + body + PAD... + 8 x QUERY. Phase MERGE: body = interleaved digit pairs;
phase CARRY: body = cells (values 0..19). One step: per position, predict the next token (PAD = deleted);
then compaction (fixed tape op). Train: i.i.d. single transitions (teacher forcing), including the
fixed point (identity). Eval: rollout from the input until the state stops changing.
arm "U" (answer-only baseline): untied stack E + 2 blocks + D, full attention, one forward pass; the sum
digit i is read at the 'a_i' token of triple i (same token interface, no rewrite supervision).
arm "SP" (autoregressive baseline): same untied stack, causal, sequence [PM] body SEP s_0 .. s_n (sum digits
LSB first, the digit-aligned reversed format), loss on the answer only, greedy decoding; RoPE tables
extended to 128 positions. arm "SPpos": SP plus a learned pair-index embedding (position coupling): pair i's
tokens and answer digit i share index i + offset, with a random offset per row in training so that every
index embedding up to 31 is trained (offset 0 at evaluation). A full rewrite-trace scratchpad does not fit (n x iterations tokens).
Usage: train_v2c.py '<json spec>'  spec: name, seed, [arm=LR, steps=500, local=1, randstr=0.3, nmax=8, threads]"""
import json
import os
import random
import sys
import time
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import bench_v2c as C  # noqa: E402
from lvr import data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402
from lvr.training import per_example_ce  # noqa: E402

PM, PC = D.TASK_TOK[1], D.TASK_TOK[2]
QS, L = D.QUERY_START, D.SEQ_LEN


def row(phase, body):
    r = [phase] + list(body)
    assert len(r) <= QS
    return r + [D.PAD] * (QS - len(r)) + [D.QUERY] * D.N_QUERY


def transitions(body):
    """List of (state_row, target_row_before_compaction) along the reference trajectory, incl. fixed point."""
    traj = C.ref_steps(body)
    out = []
    tgt = [PC] + [t for i in range(len(body) // 3) for t in (D.PAD, D.NUM0 + traj[0][i], D.PAD)]
    out.append((row(PM, body), row(PC, tgt[1:])))
    for s, s2 in zip(traj, traj[1:] + [traj[-1]]):
        out.append((row(PC, [D.NUM0 + v for v in s]), row(PC, [D.NUM0 + v for v in s2])))
    return out


def compact(x):
    body = x[:, 1:QS]
    idx = torch.argsort((body == D.PAD).to(torch.int8), dim=1, stable=True)
    y = x.clone(); y[:, 1:QS] = torch.gather(body, 1, idx)
    return y


def main():
    spec = json.loads(sys.argv[1])
    seed, steps, local = spec["seed"], spec.get("steps", 500), spec.get("local", 1)
    randstr, nmax = spec.get("randstr", 0.3), spec.get("nmax", 8)
    torch.set_num_threads(spec.get("threads", 6)); torch.manual_seed(seed)
    rng = random.Random(seed)
    out = ROOT / "runs_v2c" / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    arm = spec.get("arm", "LR")
    sp_pos = arm == "SPpos"
    if sp_pos:
        arm = "SP"
    if arm in ("U", "SP"):
        local = 0
    m = build(dict(MODEL_CFGS["U" if arm in ("U", "SP") else "I"], pos="rope"))
    if sp_pos:
        m.pidx = torch.nn.Embedding(32, MODEL_CFGS["U"]["d"]); torch.nn.init.trunc_normal_(m.pidx.weight, std=0.02)
    if sp_pos and spec.get("nope", 0):                    # position coupling only, no RoPE (as in the literature)
        for blk in [m.enc, *m.core.blocks, m.dec]:
            blk.rope = False
    if arm == "SP":
        from lvr.models import rope_tables
        for blk in [m.enc, *m.core.blocks, m.dec]:
            c, s_ = rope_tables(128, blk.d // blk.h)
            blk.rcos, blk.rsin = c, s_
    task = spec.get("task", "add")
    if task == "expr":
        C.P_EXPR = spec.get("mod", 97)          # read at call time by the generator and reference step
    V = D.NUM0 + C.P_EXPR if task == "expr" else D.VOCAB_SIZE
    if task == "expr":
        assert arm in ("LR", "GR"), "C-EXPR pilot: rewrite arms only so far"
        m.emb = torch.nn.Embedding(V, MODEL_CFGS["I"]["d"]); torch.nn.init.trunc_normal_(m.emb.weight, std=0.02)
    m.rw_head = torch.nn.Linear(MODEL_CFGS["I"]["d"], V)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
    ar = torch.arange(L)
    band = (ar[:, None] - ar[None, :]).abs() <= local if local else torch.ones(L, L, dtype=torch.bool)
    eye = torch.eye(L, dtype=torch.bool)

    def step_logits(x):
        keep = x != D.PAD
        mm = ((band[None] & keep[:, None, :]) | eye[None])[:, None]
        return m.rw_head(m.R(m.enc(m.emb(x), mm), mm)[:, :QS])

    def u_logits(x):
        keep = x != D.PAD
        mm = (keep[:, None, :] | eye[None])[:, None]
        z = m.enc(m.emb(x), mm)
        for b in m.core.blocks if hasattr(m.core, "blocks") else m.core:
            z = b(z, mm)
        return m.rw_head(m.ln_f(m.dec(z, mm))[:, :QS])

    def u_target(body, o):
        t = [D.IGNORE] * QS
        for i, dgt in enumerate(o):
            t[1 + 3 * i + 1] = D.NUM0 + dgt
        return t

    def u_batch(bs=128):
        xs, ts = [], []
        while len(xs) < bs:
            if rng.random() < randstr:
                k = rng.randint(1, nmax + 1)
                a = [rng.randrange(10) for _ in range(k)]; b = [rng.randrange(10) for _ in range(k)]
                body = [t for x_, y_ in zip(a, b) for t in (D.SEP, D.NUM0 + x_, D.NUM0 + y_)]
                tot = int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
                o = [int(c) for c in str(tot).zfill(k)[::-1]][:k]   # top carry dropped (no slot)
            else:
                n = rng.randint(1, nmax)
                body, o = C.gen_add(rng, n, rng.choice([None] + list(range(1, n + 1))))
            xs.append(row(PM, body)); ts.append(u_target(body, o))
        return torch.tensor(xs), torch.tensor(ts)

    def u_evaluate(n, cnt=256, er=random.Random(4242)):
        xs, ts = [], []
        for _ in range(cnt):
            body, o = C.gen_add(er, n, er.choice([None] + list(range(1, n + 1))))
            xs.append(row(PM, body)); ts.append(u_target(body, o))
        x, t = torch.tensor(xs), torch.tensor(ts)
        m.eval()
        with torch.no_grad():
            p = u_logits(x).argmax(-1)
        m.train()
        ok = ((p == t) | (t == D.IGNORE)).all(1).float().mean()
        return round(float(ok), 4), None

    def sp_seq(body, o):
        return [PM] + list(body) + [D.SEP] + [D.NUM0 + v for v in o]

    def pair_index(x, train):
        B, Lx = x.shape
        k = (x == D.SEP).sum(1) - 1                       # pairs per row (the last SEP ends the body)
        pos = torch.arange(Lx)[None].expand(B, Lx)
        a0 = 3 * k[:, None] + 2                          # first answer position
        idx = torch.where(pos < a0, ((pos - 1).clamp(min=0) // 3), pos - a0).clamp(max=31)
        if train:
            off = (torch.rand(B) * (32 - (k + 1)).clamp(min=1)).long()
            idx = (idx + off[:, None]).clamp(max=31)
        return idx

    def sp_logits(x, train=True):
        Lx = x.shape[1]
        causal = torch.ones(Lx, Lx, dtype=torch.bool).tril()
        mm = (causal[None] & (x != D.PAD)[:, None, :] | torch.eye(Lx, dtype=torch.bool)[None])[:, None]
        h = m.emb(x) + (m.pidx(pair_index(x, train and m.training)) if sp_pos else 0)
        z = m.core(m.enc(h, mm), mm)
        return m.rw_head(m.ln_f(m.dec(z, mm)))

    def sp_batch(bs=128):
        seqs, plen = [], []
        while len(seqs) < bs:
            if rng.random() < randstr:
                k = rng.randint(1, nmax + 1)
                a = [rng.randrange(10) for _ in range(k)]; b = [rng.randrange(10) for _ in range(k)]
                body = [t for x_, y_ in zip(a, b) for t in (D.SEP, D.NUM0 + x_, D.NUM0 + y_)]
                tot = int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
                o = [int(c) for c in str(tot).zfill(k)[::-1]][:k]
            else:
                n = rng.randint(1, nmax)
                body, o = C.gen_add(rng, n, rng.choice([None] + list(range(1, n + 1))))
            seqs.append(sp_seq(body, o)); plen.append(len(body) + 2)
        Lx = max(map(len, seqs))
        x = torch.tensor([q + [D.PAD] * (Lx - len(q)) for q in seqs])
        t = torch.full_like(x, D.IGNORE)
        for i, (q, p0) in enumerate(zip(seqs, plen)):
            t[i, p0 - 1:len(q) - 1] = x[i, p0:len(q)]
        return x, t

    def sp_evaluate(n, cnt=256, er=random.Random(4242)):
        xs, outs = [], []
        for _ in range(cnt):
            body, o = C.gen_add(er, n, er.choice([None] + list(range(1, n + 1))))
            xs.append([PM] + body + [D.SEP]); outs.append([D.NUM0 + v for v in o])
        x = torch.tensor(xs)
        m.eval()
        with torch.no_grad():
            for _ in range(n + 1):
                x = torch.cat([x, sp_logits(x)[:, -1].argmax(-1, keepdim=True)], 1)
        m.train()
        ok = (x[:, -(n + 1):] == torch.tensor(outs)).all(1).float().mean()
        return round(float(ok), 4), None

    PE = D.TASK_TOK[3]

    def expr_targets(t):
        """Per-token targets of one reference step before compaction (redex -> value, PAD, PAD)."""
        nxt, out, i = C.expr_step(t), [], 0
        j = 0
        while i < len(t):
            k = 2 if t[i] == C.NEG and i + 1 < len(t) and t[i + 1] >= D.NUM0 else \
                3 if t[i] in C._BIN and i + 2 < len(t) and t[i + 1] >= D.NUM0 and t[i + 2] >= D.NUM0 else 1
            out += [nxt[j]] + [D.PAD] * (k - 1); i += k; j += 1
        return out

    def expr_batch(bs=128):
        xs, ts = [], []
        while len(xs) < bs:
            if rng.random() < randstr:
                body = [rng.choice([C.NEG, *C._BIN]) if rng.random() < 0.45 else D.NUM0 + rng.randrange(C.P_EXPR)
                        for _ in range(rng.randint(3, 20))]
            else:
                tr = C.expr_traj(C.gen_expr(rng, rng.randint(1, spec.get("dmax", 3)))[0])
                body = rng.choice(tr)
            xs.append(row(PE, body)); ts.append(row(PE, expr_targets(body)))
        x, t = torch.tensor(xs), torch.tensor(ts)
        t = torch.where(x[:, :QS] != D.PAD, t[:, :QS], torch.full_like(t[:, :QS], D.IGNORE))
        return x, t

    def expr_evaluate(d, cnt=256, er=random.Random(4242)):
        xs, vals = [], []
        for _ in range(cnt):
            t, v = C.gen_expr(er, d)
            xs.append(row(PE, t)); vals.append(D.NUM0 + v)
        x = torch.tensor(xs); done = torch.zeros(cnt, dtype=torch.bool); iters = torch.zeros(cnt, dtype=torch.long)
        m.eval()
        with torch.no_grad():
            tg = torch.tensor([row(PE, expr_targets([int(v) for v in r[1:QS] if v != D.PAD])) for r in x])[:, :QS]
            red = (x[:, :QS] < D.NUM0) & (x[:, :QS] > D.SEP) & (tg >= D.NUM0)      # op/NEG tokens that reduce
            red[:, 0] = False
            redex_acc = float((step_logits(x).argmax(-1) == tg)[red].float().mean())
            for i in range(3 * d + 5):
                lg = step_logits(x)
                nx = x.clone(); live = x[:, :QS] != D.PAD
                nx[:, :QS] = torch.where(live, lg.argmax(-1), x[:, :QS])
                nx = compact(nx)
                same = (nx == x).all(1)
                iters = torch.where(~done & same, torch.full_like(iters, i), iters)
                done |= same; x = torch.where(done[:, None], x, nx)
                if done.all():
                    break
        m.train()
        ok = ((x[:, 1] == torch.tensor(vals)) & (x[:, 2] == D.PAD) & done).float().mean()
        return round(float(ok), 4), round(float((iters == d).float().mean()), 4), round(redex_acc, 4)

    def batch(bs=128):
        xs, ts = [], []
        while len(xs) < bs:
            u = rng.random()
            if u < randstr / 2:      # random carry state (cells 0..18), length <= trained max
                cells = [rng.randrange(19) for _ in range(rng.randint(1, nmax + 1))]
                nxt = [(c % 10) + (1 if i and cells[i - 1] >= 10 else 0) for i, c in enumerate(cells)]
                xs.append(row(PC, [D.NUM0 + v for v in cells])); ts.append(row(PC, [D.NUM0 + v for v in nxt]))
                continue
            if u < randstr:          # random merge state (digit pairs incl. non-zero top pair)
                k = rng.randint(1, nmax + 1)
                body = [t for _ in range(k) for t in (D.SEP, D.NUM0 + rng.randrange(10), D.NUM0 + rng.randrange(10))]
            else:
                n = rng.randint(1, nmax)
                ch = rng.choice([None] + list(range(1, n + 1)))
                body, _ = C.gen_add(rng, n, ch)
            tr = transitions(body)
            if u < randstr:
                tr = tr[:1]
            s, t = rng.choice(tr)
            xs.append(s); ts.append(t)
        x, t = torch.tensor(xs), torch.tensor(ts)
        t = torch.where(x[:, :QS] != D.PAD, t[:, :QS], torch.full_like(t[:, :QS], D.IGNORE))
        return x, t

    def evaluate(n, cnt=256, er=random.Random(4242)):
        ok = it_ok = 0
        xs, outs, lens = [], [], []
        for _ in range(cnt):
            ch = er.choice([None] + list(range(1, n + 1)))
            body, o = C.gen_add(er, n, ch)
            xs.append(row(PM, body)); outs.append(o); lens.append(len(C.ref_steps(body)))
        x = torch.tensor(xs); done = torch.zeros(cnt, dtype=torch.bool); iters = torch.zeros(cnt, dtype=torch.long)
        m.eval()
        with torch.no_grad():
            for i in range(3 * n + 6):
                lg = step_logits(x)
                nx = x.clone(); live = x[:, :QS] != D.PAD
                nx[:, :QS] = torch.where(live, lg.argmax(-1), x[:, :QS])
                nx = compact(nx)
                same = (nx == x).all(1)
                iters = torch.where(~done & same, torch.full_like(iters, i), iters)
                done |= same; x = torch.where(done[:, None], x, nx)
                if done.all():
                    break
        m.train()
        for b in range(cnt):
            cells = [int(t) - D.NUM0 for t in x[b, 1:QS] if t != D.PAD]
            ok += cells == outs[b] and int(x[b, 0]) == PC
            it_ok += int(iters[b]) == lens[b]
        return round(ok / cnt, 4), round(it_ok / cnt, 4)

    log = open(out / "log.jsonl", "a"); t0 = time.time()
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = 1e-3 * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * st / steps)))
        bf, lf = {"U": (u_batch, u_logits), "SP": (sp_batch, sp_logits)}.get(arm, (batch, step_logits))
        if task == "expr":
            bf = expr_batch
        x, t = bf()
        loss = per_example_ce(lf(x), t).mean()
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % 250 == 0 or st == steps:
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "s": round(time.time() - t0)}
            if task == "expr":
                for dd in (3, 4, 6, 8):
                    rec[f"d{dd}"], rec[f"d{dd}_iters_exact"], rec[f"d{dd}_redex"] = expr_evaluate(dd)
            else:
                for n in (8, 12, 16, 20):
                    rec[f"n{n}"], rec[f"n{n}_iters_exact"] = {"U": u_evaluate, "SP": sp_evaluate}.get(arm, evaluate)(n)
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": spec, "final": rec}, indent=1))


if __name__ == "__main__":
    main()
