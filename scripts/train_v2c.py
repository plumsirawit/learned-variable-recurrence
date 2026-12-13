#!/usr/bin/env python3
"""v2-C PILOT runner (pipeline check only until the v2-C preregistration is frozen): C-ADD with a learned
rewrite step, iterated to a fixed point.

State = token row: [phase] + body + PAD... + 8 x QUERY. Phase MERGE: body = interleaved digit pairs;
phase CARRY: body = cells (values 0..19). One step: per position, predict the next token (PAD = deleted);
then compaction (fixed tape op). Train: i.i.d. single transitions (teacher forcing), including the
fixed point (identity). Eval: rollout from the input until the state stops changing.
arm "U" (answer-only baseline): untied stack E + 2 blocks + D, full attention, one forward pass; the sum
digit i is read at the 'a_i' token of triple i (same token interface, no rewrite supervision).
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
    if arm == "U":
        local = 0
    m = build(dict(MODEL_CFGS["U" if arm == "U" else "I"], pos="rope"))
    m.rw_head = torch.nn.Linear(MODEL_CFGS["I"]["d"], D.VOCAB_SIZE)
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
        x, t = (u_batch if arm == "U" else batch)()
        loss = per_example_ce((u_logits if arm == "U" else step_logits)(x), t).mean()
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % 250 == 0 or st == steps:
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "s": round(time.time() - t0)}
            for n in (8, 12, 16, 20):
                rec[f"n{n}"], rec[f"n{n}_iters_exact"] = (u_evaluate if arm == "U" else evaluate)(n)
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": spec, "final": rec}, indent=1))


if __name__ == "__main__":
    main()
