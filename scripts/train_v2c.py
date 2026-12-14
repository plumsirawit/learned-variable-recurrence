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
import collections
import json
import os
import random
import sys
import time
from pathlib import Path

DEVICE = json.loads(sys.argv[1]).get("device", "cpu") if len(sys.argv) > 1 else "cpu"
if DEVICE == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""      # CPU jobs must not create a CUDA context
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
TEST_SEED, N_TEST = 20261214, 1000      # fixed at the v2-C freeze; test sets are evaluated once, at the end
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
    torch.set_num_threads(spec.get("threads", 6))
    if DEVICE == "cuda":
        # GPU only when no other user has a GPU process (owner rule); explicit per-job VRAM cap
        tot = torch.cuda.get_device_properties(0).total_memory
        torch.cuda.set_per_process_memory_fraction(min(1.0, spec.get("vram_gb", 2) * 2**30 / tot))
        torch.set_default_device("cuda")
    torch.manual_seed(seed)
    rng = random.Random(seed)
    out = ROOT / "runs_v2c" / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    arm = spec.get("arm", "LR")
    if arm == "GR":
        arm, local = "LR", 0
    if arm == "Icont":
        local = 0
    arm = {"AR": "SP", "ARpos": "SPpos"}.get(arm, arm)      # AR* = answer-only autoregressive (pilot name SP*)
    sp_trace = arm == "ARtrace"                            # trace-supervised scratchpad, with position coupling
    sp_pos = arm in ("SPpos", "ARtrace")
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
        assert arm in ("LR", "U", "Icont"), "C-EXPR arms: LR, GR, LR-tree, U, I-cont"
        m.emb = torch.nn.Embedding(V, MODEL_CFGS["I"]["d"]); torch.nn.init.trunc_normal_(m.emb.weight, std=0.02)
    m.rw_head = torch.nn.Linear(MODEL_CFGS["I"]["d"], V)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
    ar = torch.arange(L)
    band = (ar[:, None] - ar[None, :]).abs() <= local if local else torch.ones(L, L, dtype=torch.bool)
    eye = torch.eye(L, dtype=torch.bool)

    blocks = [mod for mod in m.modules() if mod.__class__.__name__ == "Block"]

    def trimmed(x, fn):
        """Exact speed-up: drop the all-PAD columns between the longest body and the query slots. PAD keys
        are masked and PAD outputs are never used, and the kept tokens keep their original RoPE positions,
        so the logits at live positions are unchanged. fn(xt, band_t, eye_t) -> logits [B, Lt, V]."""
        if spec.get("notrim"):                             # reference path (equivalence check only)
            return fn(x, band, eye)[:, :QS]
        nz = (x[:, :QS] != D.PAD).any(0).nonzero()
        Lb = int(nz.max()) + 1 if nz.numel() else 1          # (an untrained step may delete every token)
        pos = torch.cat([torch.arange(Lb), torch.arange(QS, L)])
        for b_ in blocks:
            b_.pos_ids = pos
        try:
            lg = fn(x[:, pos], band[pos][:, pos], torch.eye(len(pos), dtype=torch.bool))
        finally:
            for b_ in blocks:
                b_.pos_ids = None
        out = lg.new_zeros(x.shape[0], QS, lg.shape[-1])
        out[:, :Lb] = lg[:, :Lb]
        return out

    def step_logits(x):
        def f(xt, bd, ey):
            keep = xt != D.PAD
            mm = ((bd[None] & keep[:, None, :]) | ey[None])[:, None]
            return m.rw_head(m.R(m.enc(m.emb(xt), mm), mm))
        return trimmed(x, f)

    def u_logits(x):
        def f(xt, bd, ey):
            keep = xt != D.PAD
            mm = (keep[:, None, :] | ey[None])[:, None]
            return m.rw_head(m.ln_f(m.dec(m.core(m.enc(m.emb(xt), mm), mm), mm)))
        return trimmed(x, f)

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

    def u_evaluate(n, er, cnt=256):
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
        return round(float(ok), 4), None, {}

    def sp_answer(body, o):
        if not sp_trace:
            return [D.NUM0 + v for v in o]
        cells = [body[3 * i + 1] + body[3 * i + 2] - 2 * D.NUM0 for i in range(len(body) // 3)]
        ans, c = [], 0
        for cl in cells:                                  # carry trace: (cell, carry in, digit) per position
            ans += [D.NUM0 + cl, D.NUM0 + c, D.NUM0 + (cl + c) % 10]; c = int(cl + c >= 10)
        assert [a - D.NUM0 for a in ans[2::3]] == list(o)[:len(cells)]
        return ans

    def sp_seq(body, o):
        return [PM] + list(body) + [D.SEP] + sp_answer(body, o)

    W = 3 if sp_trace else 1                             # answer tokens per pair: (cell, carry, digit) or digit

    def pair_index(x, train):
        """Position coupling, causally aligned: input pair i's tokens get index i; in the answer region the
        position that PREDICTS a token of pair i (i.e. the token before it, from the final SEP on) gets i."""
        B, Lx = x.shape
        k = (x == D.SEP).sum(1) - 1                       # pairs per row (the last SEP ends the body)
        pos = torch.arange(Lx)[None].expand(B, Lx)
        a0 = 3 * k[:, None] + 2                          # first answer position
        idx = torch.where(pos < a0 - 1, ((pos - 1).clamp(min=0) // 3), (pos + 1 - a0) // W).clamp(max=31)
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

    def sp_evaluate(n, er, cnt=256):
        xs, outs = [], []
        for _ in range(cnt):
            body, o = C.gen_add(er, n, er.choice([None] + list(range(1, n + 1))))
            xs.append([PM] + body + [D.SEP]); outs.append(sp_answer(body, o))
        x = torch.tensor(xs); na = W * (n + 1)
        m.eval()
        with torch.no_grad():
            for _ in range(na):
                x = torch.cat([x, sp_logits(x)[:, -1].argmax(-1, keepdim=True)], 1)
        m.train()
        gen, ref = x[:, -na:], torch.tensor(outs)
        ok = (gen[:, W - 1::W] == ref[:, W - 1::W]).all(1).float().mean()
        extra = {"trace": round(float((gen == ref).all(1).float().mean()), 4)} if sp_trace else {}
        return round(float(ok), 4), None, extra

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

    def rollout(x, maxit, refs):
        """Iterate the learned step (with the fixed compaction tape) until the state stops changing.
        Returns final states, halting iteration, and whether every intermediate state matched `refs`
        (refs[b] = reference states after step 1, 2, ...; compared on the body)."""
        cnt = x.shape[0]
        done = torch.zeros(cnt, dtype=torch.bool); iters = torch.zeros(cnt, dtype=torch.long)
        traj_ok = torch.ones(cnt, dtype=torch.bool)
        for i in range(maxit):
            lg = step_logits(x)
            nx = x.clone(); live = x[:, :QS] != D.PAD
            nx[:, :QS] = torch.where(live, lg.argmax(-1), x[:, :QS])
            nx = compact(nx)
            same = (nx == x).all(1)
            iters = torch.where(~done & same, torch.full_like(iters, i), iters)
            done |= same; x = torch.where(done[:, None], x, nx)
            xl, dl, sl = x[:, 1:QS].tolist(), done.tolist(), same.tolist()
            for b in range(cnt):
                if not dl[b] or sl[b]:
                    ref = refs[b][min(i, len(refs[b]) - 1)]
                    if [v for v in xl[b] if v != D.PAD] != ref:
                        traj_ok[b] = False
            if done.all():
                break
        return x, done, iters, traj_ok

    def expr_evaluate(d, er, cnt=256):
        xs, vals, refs = [], [], []
        for _ in range(cnt):
            t, v = C.gen_expr(er, d)
            xs.append(row(PE, t)); vals.append(D.NUM0 + v); refs.append(C.expr_traj(t)[1:])
        x = torch.tensor(xs)
        m.eval()
        with torch.no_grad():
            # oracle-state step metrics on the input state
            tg = torch.tensor([row(PE, expr_targets([v for v in r[1:QS] if v != D.PAD])) for r in x.tolist()])[:, :QS]
            live = x[:, :QS] != D.PAD; live[:, 0] = False
            pr = step_logits(x).argmax(-1)
            red = live & (x[:, :QS] < D.NUM0) & (tg >= D.NUM0)            # op/NEG tokens that reduce
            redex_acc = float((pr == tg)[red].float().mean())                      # local arithmetic
            struct = ((pr == D.PAD) == (tg == D.PAD)) & (red | (pr == tg) | (tg == D.PAD))
            struct_ok = (struct | ~live).all(1)                                    # reduce/delete/copy pattern
            step_ok = ((pr == tg) | ~live).all(1)                                  # whole next state
            x, done, iters, traj_ok = rollout(x, 3 * d + 5, refs)
        m.train()
        ok = ((x[:, 1] == torch.tensor(vals)) & (x[:, 2] == D.PAD) & done).float().mean()
        mean = lambda v: round(float(v.float().mean()), 4)
        return mean(ok), mean(iters == d), {"redex": round(redex_acc, 4), "struct": mean(struct_ok),
                                            "step": mean(step_ok), "traj": mean(traj_ok),
                                            "iters": mean(iters + 1)}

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

    def evaluate(n, er, cnt=256):
        xs, outs, refs, ss, ts = [], [], [], [], []
        for _ in range(cnt):
            body, o = C.gen_add(er, n, er.choice([None] + list(range(1, n + 1))))
            traj = C.ref_steps(body)
            xs.append(row(PM, body)); outs.append(o); refs.append([[D.NUM0 + v for v in c] for c in traj])
            s_, t_ = er.choice(transitions(body)); ss.append(s_); ts.append(t_)        # oracle state
        x = torch.tensor(xs)
        m.eval()
        with torch.no_grad():
            so, to = torch.tensor(ss), torch.tensor(ts)
            pr = step_logits(so).argmax(-1); live = so[:, :QS] != D.PAD
            step_ok = ((pr == to[:, :QS]) | ~live).all(1)
            x, done, iters, traj_ok = rollout(x, 3 * n + 6, refs)
        m.train()
        xl = x.tolist()
        ok = torch.tensor([[t - D.NUM0 for t in xl[b][1:QS] if t != D.PAD] == outs[b] and xl[b][0] == PC
                           for b in range(cnt)]) & done
        lens = torch.tensor([len(r) for r in refs])
        mean = lambda v: round(float(v.float().mean()), 4)
        return mean(ok), mean(iters == lens), {"step": mean(step_ok), "traj": mean(traj_ok), "iters": mean(iters + 1)}

    # ---------- U on C-EXPR: answer read at the first body token ----------
    def ue_batch(bs=128):
        xs, ts = [], []
        while len(xs) < bs:
            t, v = C.gen_expr(rng, rng.randint(1, spec.get("dmax", 3)))
            xs.append(row(PE, t)); tt = [D.IGNORE] * QS; tt[1] = D.NUM0 + v; ts.append(tt)
        return torch.tensor(xs), torch.tensor(ts)

    def ue_evaluate(d, er, cnt=256):
        xs, vals = [], []
        for _ in range(cnt):
            t, v = C.gen_expr(er, d)
            xs.append(row(PE, t)); vals.append(D.NUM0 + v)
        m.eval()
        with torch.no_grad():
            p = u_logits(torch.tensor(xs))[:, 1].argmax(-1)
        m.train()
        return round(float((p == torch.tensor(vals)).float().mean()), 4), None, {}

    # ---------- I-cont: continuous loop z <- R(z), in-place (uncompacted) per-iteration targets ----------
    def add_inplace_traj(body):
        """Targets (length-QS rows) per iteration for C-ADD, positions fixed: cell i lives at 1 + 3i + 1."""
        traj, rows = C.ref_steps(body), []
        for cells in traj:
            r = [PC] + [D.PAD] * (QS - 1)
            for i, c in enumerate(cells):
                r[1 + 3 * i + 1] = D.NUM0 + c
            rows.append(r)
        return rows

    def expr_inplace_traj(t, cap=40):
        """Targets per iteration for C-EXPR with fixed positions (reduced op keeps its slot; children -> PAD);
        iterates the reference rule until nothing changes (works for any token string)."""
        live = [(1 + i, tok) for i, tok in enumerate(t)]
        rows = []
        for _ in range(cap):
            toks = [tk for _, tk in live]
            nxt = C.expr_step(toks)
            if nxt == toks:
                break
            new, i = [], 0
            while i < len(live):
                tk = live[i][1]
                k = 2 if tk == C.NEG and i + 1 < len(live) and live[i + 1][1] >= D.NUM0 else \
                    3 if tk in C._BIN and i + 2 < len(live) and live[i + 1][1] >= D.NUM0 and live[i + 2][1] >= D.NUM0 else 1
                new.append((live[i][0], nxt[len(new)])); i += k
            live = new
            r = [PE] + [D.PAD] * (QS - 1)
            for pp, tk in live:
                r[pp] = tk
            rows.append(r)
        return rows

    def ic_iterate(x, T):
        outs = []

        def f(xt, bd, ey):
            keep = xt != D.PAD
            mm = (keep[:, None, :] | ey[None])[:, None]
            z = m.enc(m.emb(xt), mm)
            for _ in range(T):
                z = m.R(z, mm)
                outs.append(m.rw_head(z))
            return torch.stack(outs, 0)                    # [T, B, Lt, V] -> trimmed() handles dim 1..
        st = trimmed(x, lambda xt, bd, ey: f(xt, bd, ey).permute(1, 2, 0, 3).flatten(2))
        return list(st.view(x.shape[0], QS, T, -1).permute(2, 0, 1, 3))

    def ic_batch(bs=128):
        xs, trs = [], []
        while len(xs) < bs:
            if task == "expr":
                if rng.random() < randstr:
                    body = [rng.choice([C.NEG, *C._BIN]) if rng.random() < 0.45 else D.NUM0 + rng.randrange(C.P_EXPR)
                            for _ in range(rng.randint(3, 20))]
                else:
                    body = C.gen_expr(rng, rng.randint(1, spec.get("dmax", 3)))[0]
                xs.append(row(PE, body)); tr = expr_inplace_traj(body)
                if not tr:
                    tr = [row(PE, body)]
            else:
                if rng.random() < randstr:
                    k = rng.randint(1, nmax + 1)
                    body = [t for _ in range(k) for t in (D.SEP, D.NUM0 + rng.randrange(10), D.NUM0 + rng.randrange(10))]
                else:
                    n = rng.randint(1, nmax)
                    body, _ = C.gen_add(rng, n, rng.choice([None] + list(range(1, n + 1))))
                xs.append(row(PM, body)); tr = add_inplace_traj(body)
            trs.append(tr)
        return torch.tensor(xs), trs

    def ic_loss(x, trs):
        T = max(map(len, trs)) + 1                              # one extra iteration: the fixed point is stable
        outs = ic_iterate(x, T)
        live = x[:, :QS] != D.PAD
        tot = 0.0
        for t_, lg in enumerate(outs):
            tg = torch.tensor([tr[min(t_, len(tr) - 1)][:QS] for tr in trs])
            tg = torch.where(live, tg, torch.full_like(tg, D.IGNORE))
            tg[:, 0] = D.IGNORE
            tot = tot + per_example_ce(lg, tg).mean()
        return tot / T

    def ic_evaluate(n, er, cnt=256):
        xs, finals, lens, trs = [], [], [], []
        for _ in range(cnt):
            if task == "expr":
                body, _ = C.gen_expr(er, n); tr = expr_inplace_traj(body); xs.append(row(PE, body))
            else:
                body, _ = C.gen_add(er, n, er.choice([None] + list(range(1, n + 1))))
                tr = add_inplace_traj(body); xs.append(row(PM, body))
            finals.append(tr[-1][:QS]); lens.append(len(tr)); trs.append(tr)
        x = torch.tensor(xs); live = x[:, :QS] != D.PAD
        Tmax = 3 * n + 6
        m.eval()
        with torch.no_grad():
            outs = ic_iterate(x, Tmax)
        m.train()
        preds = [torch.where(live, lg.argmax(-1), torch.zeros_like(x[:, :QS])) for lg in outs]
        halt = torch.full((cnt,), Tmax, dtype=torch.long); final = preds[-1].clone()
        for t_ in range(1, Tmax):
            hit = (preds[t_] == preds[t_ - 1]).all(1) & (halt == Tmax)
            halt[hit] = t_; final[hit] = preds[t_][hit]
        fin = torch.tensor(finals); fin[:, 0] = 0; final[:, 0] = 0
        fin = torch.where(live, fin, torch.zeros_like(fin))
        ok = (final == fin).all(1).float().mean()
        it = (halt == torch.tensor(lens)).float().mean()          # stops one iteration after the last change
        traj_ok = torch.ones(cnt, dtype=torch.bool)               # read-out at iteration t = reference state t
        for t_ in range(Tmax):
            ref = torch.tensor([trs[b][min(t_, lens[b] - 1)][:QS] for b in range(cnt)]); ref[:, 0] = 0
            ref = torch.where(live, ref, torch.zeros_like(ref)); pt = preds[t_].clone(); pt[:, 0] = 0
            traj_ok &= ((pt == ref).all(1) | (halt <= t_))
        return round(float(ok), 4), round(float(it), 4), {"traj": round(float(traj_ok.float().mean()), 4),
                                                          "iters": round(float((halt + 1).float().mean()), 4)}

    # ---- C2 (weak supervision), LR arms only. Inactive unless spec sets trace_k or st, so v2-C runs are unchanged.
    # trace_k: number of distinct traced training instances (a fixed pool, drawn from a separate RNG); every
    #   trace target in training comes from these k trajectories.
    # st: fraction of each batch taken from verified self-training pairs: the model rolls out on fresh
    #   answer-only instances (final answer known, no trace); rollouts whose final state is the correct answer
    #   (and that halt) contribute their own (state, predicted rewrite) pairs. Sampling temperature st_temp
    #   (0 = greedy). Refresh every st_every steps with st_n instances; FIFO buffer of st_buf pairs.
    trace_k, st_q = spec.get("trace_k"), spec.get("st", 0.0)
    c2 = arm == "LR" and (trace_k is not None or st_q > 0)
    smax = spec.get("dmax", 3) if task == "expr" else nmax
    st_info = {"answers_seen": 0, "verified": 0, "buf": 0}

    def draw_instance(r):
        if task == "expr":
            t_, v_ = C.gen_expr(r, r.randint(1, smax))
            return row(PE, t_), v_
        n_ = r.randint(1, smax)
        body_, o_ = C.gen_add(r, n_, r.choice([None] + list(range(1, n_ + 1))))
        return row(PM, body_), o_

    def inst_pairs(xrow):
        if task == "expr":
            t_ = [v for v in xrow[1:QS] if v != D.PAD]
            return [(row(PE, s_), row(PE, expr_targets(s_))) for s_ in C.expr_traj(t_)]
        return transitions([v for v in xrow[1:QS] if v != D.PAD])

    pool = None
    if c2 and trace_k:
        prng = random.Random(seed * 1000 + 7919)
        pool = [inst_pairs(draw_instance(prng)[0]) for _ in range(trace_k)]
    buf = collections.deque(maxlen=spec.get("st_buf", 20000))

    def answer_ok(x, ans):
        if task == "expr":
            return (x[:, 1] == torch.tensor([D.NUM0 + a for a in ans])) & (x[:, 2] == D.PAD)
        xl = x.tolist()
        return torch.tensor([xl[b][0] == PC and [t_ - D.NUM0 for t_ in xl[b][1:QS] if t_ != D.PAD] == ans[b]
                             for b in range(len(ans))])

    def st_refresh():
        insts = [draw_instance(rng) for _ in range(spec.get("st_n", 256))]
        x = torch.tensor([i_[0] for i_ in insts]); ans = [i_[1] for i_ in insts]
        temp = spec.get("st_temp", 0.0)
        recs, done = [], torch.zeros(len(insts), dtype=torch.bool)
        m.eval()
        with torch.no_grad():
            for _ in range(3 * smax + 6):
                lg = step_logits(x)
                pr = lg.argmax(-1) if temp == 0 else torch.distributions.Categorical(logits=lg / temp).sample()
                live = x[:, :QS] != D.PAD
                nx = x.clone(); nx[:, :QS] = torch.where(live, pr, x[:, :QS]); nx = compact(nx)
                same = (nx == x).all(1)
                recs.append((x, torch.where(live, pr, torch.full_like(pr, D.IGNORE)), ~done))
                done |= same; x = torch.where(done[:, None], x, nx)
                if done.all():
                    break
        m.train()
        ok = answer_ok(x, ans) & done
        for xs_, ts_, act in recs:
            for b in (ok & act).nonzero().flatten().tolist():
                buf.append((xs_[b].clone(), ts_[b].clone()))
        st_info["answers_seen"] += len(insts); st_info["verified"] += int(ok.sum()); st_info["buf"] = len(buf)

    def c2_batch(bs=128):
        nb = int(round(bs * st_q)) if len(buf) >= spec.get("st_min", 256) else 0
        if pool is None:
            nb = bs if nb else 0
            if not nb:
                return None
        xs, ts = [], []
        for _ in range(bs - nb):
            s_, t_ = rng.choice(rng.choice(pool))
            xs.append(s_); ts.append(t_)
        x = torch.tensor(xs) if xs else torch.zeros(0, L, dtype=torch.long)
        t = torch.tensor(ts)[:, :QS] if ts else torch.zeros(0, QS, dtype=torch.long)
        t = torch.where(x[:, :QS] != D.PAD, t, torch.full_like(t, D.IGNORE))
        if nb:
            idx = [rng.randrange(len(buf)) for _ in range(nb)]
            x = torch.cat([x, torch.stack([buf[i][0] for i in idx])])
            t = torch.cat([t, torch.stack([buf[i][1] for i in idx])])
        return x, t

    def run_eval(mk_rng, cnt, tag):
        """Dev (fixed seed 4242 + size, 256 items) or test (fixed at the freeze, N_TEST items) per size.
        Per size: final EM, halting EM, extra metrics (step/traj/struct/redex/trace/iters) and wall-clock ms per
        item (inference incl. the hand-coded compaction and halting check; 8 CPU threads)."""
        r = {}
        if task == "expr":
            fn = {"U": ue_evaluate, "Icont": ic_evaluate}.get(arm, expr_evaluate)
            sizes, key = (3, 4, 6, 8), "d"
        else:
            fn = {"U": u_evaluate, "SP": sp_evaluate, "Icont": ic_evaluate}.get(arm, evaluate)
            sizes, key = (8, 12, 16, 20), "n"
        for z in sizes:
            t1 = time.time()
            a, b, extra = fn(z, mk_rng(z), cnt)
            r[f"{tag}_{key}{z}"], r[f"{tag}_{key}{z}_halt"] = a, b
            for k_, v_ in extra.items():
                r[f"{tag}_{key}{z}_{k_}"] = v_
            r[f"{tag}_{key}{z}_ms_per_item"] = round(1000 * (time.time() - t1) / cnt, 3)
        return r

    t0 = time.time(); start, n_active, t_prev = 1, None, 0.0
    ck = out / "ckpt.pt"
    if ck.exists():                     # resume: model, optimiser, RNG states, step; the log is truncated to match
        c = torch.load(ck, weights_only=False, map_location=DEVICE)
        m.load_state_dict(c["model"]); opt.load_state_dict(c["opt"])
        rng.setstate(c["py_rng"]); torch.set_rng_state(c["torch_rng"].cpu())
        if DEVICE == "cuda" and c.get("cuda_rng") is not None:
            torch.cuda.set_rng_state(c["cuda_rng"].cpu())
        start, n_active, t_prev = c["step"] + 1, c["n_active"], c["train_s"]
        lines = [l for l in open(out / "log.jsonl") if json.loads(l)["step"] <= c["step"]]
        open(out / "log.jsonl", "w").writelines(lines)
        print(f"resumed at step {c['step']}", flush=True)
    else:
        open(out / "log.jsonl", "w").close()
    log = open(out / "log.jsonl", "a"); t0 -= t_prev
    for st in range(start, steps + 1):
        for g in opt.param_groups:
            g["lr"] = 1e-3 * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * st / steps)))
        if arm == "Icont":
            loss = ic_loss(*ic_batch())
        else:
            bf, lf = {"U": (u_batch, u_logits), "SP": (sp_batch, sp_logits)}.get(arm, (batch, step_logits))
            if task == "expr":
                bf = ue_batch if arm == "U" else expr_batch
            if c2:
                if st_q > 0 and st % spec.get("st_every", 20) == 1:
                    st_refresh()
                bf = c2_batch
            bt = bf()
            if bt is None:                  # C2 with no traces and no verified pairs yet: nothing to learn from
                continue
            x, t = bt
            loss = per_example_ce(lf(x), t).mean()
        opt.zero_grad(); loss.backward()
        if n_active is None:      # learned parameters actually used by this arm (others, e.g. unused heads, are inactive)
            n_active = sum(p.numel() for p in m.parameters() if p.grad is not None)
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % spec.get("eval_every", 500) == 0 or st == steps:
            rec = {"step": st, "loss": round(float(loss.detach()), 6 if spec.get("notrim") is not None else 4), "s": round(time.time() - t0)}
            if c2:
                rec.update({f"st_{k_}": v_ for k_, v_ in st_info.items()})
            rec.update(run_eval(lambda size: random.Random(4242 + size), 256, "dev"))
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
            torch.save({"model": m.state_dict(), "opt": opt.state_dict(), "py_rng": rng.getstate(),
                        "torch_rng": torch.get_rng_state(), "step": st,
                        "cuda_rng": torch.cuda.get_rng_state() if DEVICE == "cuda" else None, "n_active": n_active,
                        "train_s": time.time() - t0}, ck.with_suffix(".tmp"))
            ck.with_suffix(".tmp").replace(ck)
    torch.save(m.state_dict(), out / "weights.pt")
    ck.unlink(missing_ok=True)
    test = run_eval(lambda size: random.Random(TEST_SEED * 100 + size), spec.get("n_test", N_TEST), "test")
    print(json.dumps(test), flush=True)
    (out / "result.json").write_text(json.dumps({"spec": spec, "final_dev": rec, "test": test,
                                                 "n_params_total": sum(p.numel() for p in m.parameters()),
                                                 "n_params_active": n_active,
                                                 "train_s": round(time.time() - t0)}, indent=1))


if __name__ == "__main__":
    main()
