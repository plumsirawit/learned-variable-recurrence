#!/usr/bin/env python3
"""Protocol v2 trainer (CPU or GPU): single-task, on-the-fly data (eval hashes excluded),
models U / I, arms ans (final answer only) / trace (per-iteration targets).
Usage: train_v2.py '<json spec>'   spec: name, task, model, arm, seed, [steps, bs, lr, threads, renorm, loopln, disc]
Writes $LVR_STORE/runs_v2/<name>/{log.jsonl, weights.pt, dev_per_example.npz, result.json}
and reports/v2_runs/<name>.json.  Resumable: restarts from ckpt.pt if present.
"""
import json
import math
import random
import sys
import time
from pathlib import Path
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""  # CPU-only: never create a CUDA context on the shared GPU

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import bench_v2 as B  # noqa: E402
from lvr import data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402
from lvr.training import lr_at, per_example_ce  # noqa: E402


def main():
    spec = json.loads(sys.argv[1])
    torch.set_num_threads(spec.get("threads", 6))
    task, mname, arm, seed = spec["task"], spec["model"], spec["arm"], spec["seed"]
    steps, bs, lr = spec.get("steps", 6000), spec.get("bs", 128), spec.get("lr", 1e-3)
    T = B.TASKS[task]
    assert arm == "ans" or T["trace"] or spec.get("annot") or spec.get("rewrite"), "no trace for this task"
    out = ROOT / "runs_v2" / spec["name"]
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(seed)
    rng = random.Random(seed * 7919 + task)
    excl = B.eval_hashes()
    iid = list(range(T["iid"][0], T["iid"][1] + 1))
    dm = T["dm"]
    renorm = spec.get("renorm", False)  # v2-B option; off in v2-A
    m = build(dict(MODEL_CFGS[mname], pos="rope"))
    loopln = spec.get("loopln", False)  # v2-B option: learnable LayerNorm on each loop output; off in v2-A
    if loopln:
        m.loop_ln = torch.nn.LayerNorm(MODEL_CFGS[mname]["d"])
    kextra = int(spec.get("kextra", 0))  # v2-B option: train with k = d + U{0..kextra} (absorbing traces); off in v2-A
    disc_st = spec.get("disc_st", False)  # v2-B option: answer-only disc training via straight-through state
    mask_hops = spec.get("mask_hops", False)  # v2-B option: hide num(h) in T1 inputs; off in v2-A
    disc_rl = spec.get("disc_rl", False)  # v2-B option: answer-only disc training via REINFORCE on the state
    RL = {"logp": None}
    disc = spec.get("disc", False)  # v2-B option: discrete interface state, z_t = R(z0 + E[v_{t-1}]); off in v2-A
    NULL = D.NUM_CLASSES
    if disc:
        assert mname == "I"
        m.state_emb = torch.nn.Embedding(D.NUM_CLASSES + 1, MODEL_CFGS[mname]["d"])
        torch.nn.init.normal_(m.state_emb.weight, std=0.02)
    annot = spec.get("annot", False)  # v2-B option (T3, with disc): per-token value annotations as the state
    if annot:
        assert task == 3
        dm = 1  # one tree level per iteration
    rewrite = spec.get("rewrite", False)  # v2-B option (T3, with disc): the state IS the expression, rewritten
    forest = float(spec.get("forest", 0))  # v2-B option (rewrite): fraction of training rows that are 1-3 trees
    local = int(spec.get("local", 0))     # v2-B option (rewrite): body tokens attend only within +-local
    # positions (per layer), and the expression is compacted (PAD removed) after every rewrite
    randstr = float(spec.get("randstr", 0))  # v2-B option (rewrite): fraction of rows that are random op/number
    # strings (length 3-20): the rewrite step is supervised on them (its full domain), the answer is masked
    stray = float(spec.get("stray", 0))   # v2-B option (forest): prob. of a stray operator token before each tree
    holes = int(spec.get("holes", 0))     # v2-B option (rewrite): random PAD runs up to this length in training
    if rewrite:
        assert task == 3 and disc
        dm = 1  # each iteration reduces every height-1 operator in place (children -> PAD)
    postfix = int(spec.get("postfix", 0))  # v2-B option (T2 mark): up to this many trailing unconsumed letters
    premark = int(spec.get("premark", 0))  # v2-B option (T2 mark): up to this many pre-consumed letters
    wshift = spec.get("wshift", False)  # v2-B option (T2): random word offset in training
    if annot:
        assert disc
        m.annot_emb = torch.nn.Embedding(D.NUM_CLASSES + 1, MODEL_CFGS[mname]["d"])
        torch.nn.init.normal_(m.annot_emb.weight, std=0.02)
        m.annot_head = torch.nn.Linear(MODEL_CFGS[mname]["d"], D.NUM_CLASSES + 1)
    if rewrite:
        m.rw_head = torch.nn.Linear(MODEL_CFGS[mname]["d"], D.VOCAB_SIZE)
    mark = spec.get("mark", False)  # v2-B option (T2, with disc): consumed-letter marks as extra state
    if mark:
        assert disc and task == 2
        m.mark_emb = torch.nn.Embedding(2, MODEL_CFGS[mname]["d"])
        torch.nn.init.normal_(m.mark_emb.weight, std=0.02)
        m.mark_head = torch.nn.Linear(MODEL_CFGS[mname]["d"], 2)
    opt = torch.optim.AdamW([{"params": [p for p in m.parameters() if p.dim() >= 2], "weight_decay": 0.01},
                             {"params": [p for p in m.parameters() if p.dim() < 2], "weight_decay": 0.0}],
                            lr=lr, betas=(0.9, 0.95))
    step0 = 0
    ck = out / "ckpt.pt"
    if ck.exists():
        st = torch.load(ck, weights_only=False)
        m.load_state_dict(st["model"]); opt.load_state_dict(st["opt"]); step0 = st["step"]
        rng.setstate(st["rng"]); torch.set_rng_state(st["trng"])

    def used_slots(x):
        u = torch.zeros((x.shape[0], D.N_QUERY), dtype=torch.bool)
        if task in (1, 4):
            u[:, 0] = True
        elif task == 2:
            u[:, :T["kw"]["n"]] = True
        elif task == 3:
            u[:, 0] = True
        else:
            raise ValueError("disc needs a trace task")
        return u

    OPS = set(D.OP_TOK.values())
    BSL = slice(1, D.QUERY_START)

    def annot_targets(xn, k):
        """[B, k, QUERY_START-1]: at step i, each operator token whose subtree height <= i+1 is labelled
        with its value; other operator tokens NULL; number/PAD tokens IGNORE (not predicted)."""
        P = T["kw"]["p"]
        out = np.full((len(xn), k, D.QUERY_START - 1), D.IGNORE, np.int64)
        for b in range(len(xn)):
            t = xn[b, 1:D.QUERY_START].tolist()
            hv = {}

            def parse(j):
                if t[j] in OPS:
                    ja, ha, va = parse(j + 1)
                    jb, hb, vb = parse(ja)
                    op = [o for o, c in D.OP_TOK.items() if c == t[j]][0]
                    v = (va + vb) % P if op == "+" else (va - vb) % P if op == "-" else (va * vb) % P
                    h = 1 + max(ha, hb); hv[j] = (h, v)
                    return jb, h, v
                return j + 1, 0, t[j] - D.NUM0
            parse(0)
            for j, (h, v) in hv.items():
                for i in range(k):
                    out[b, i, j] = v if h <= i + 1 else NULL
        return out

    def reduce_once(xn):
        """One parallel reduction step: every operator whose two children are numbers becomes the number
        of its value; its children become PAD. PAD holes inside the body are skipped."""
        P = T["kw"]["p"]
        out = xn.copy()
        for b in range(len(xn)):
            pos = [j for j in range(1, D.QUERY_START) if xn[b, j] != D.PAD]
            t = [int(xn[b, j]) for j in pos]
            for i in range(len(t) - 2):
                if t[i] in OPS and t[i + 1] not in OPS and t[i + 2] not in OPS:
                    va, vb = t[i + 1] - D.NUM0, t[i + 2] - D.NUM0
                    op = [o for o, c in D.OP_TOK.items() if c == t[i]][0]
                    v = (va + vb) % P if op == "+" else (va - vb) % P if op == "-" else (va * vb) % P
                    out[b, pos[i]] = D.NUM0 + v
                    out[b, pos[i + 1]] = D.PAD; out[b, pos[i + 2]] = D.PAD
        return out

    def compact(xt):
        """Left-align the live body tokens (fixed, non-learned tape operation)."""
        body = xt[:, BSL]
        live = body != D.PAD
        idx = torch.argsort((~live).to(torch.int8), dim=1, stable=True)
        out = xt.clone()
        out[:, BSL] = torch.gather(body, 1, idx)
        return out

    def add_holes(xn):
        out = np.full_like(xn, D.PAD)
        out[:, D.QUERY_START:] = xn[:, D.QUERY_START:]
        for b in range(len(xn)):
            body = [int(t) for t in xn[b, 1:D.QUERY_START] if t != D.PAD]
            room = D.QUERY_START - 1 - len(body)
            seq = [int(xn[b, 0])]
            for j, t in enumerate(body):
                if j and room > 0 and rng.random() < 0.4:
                    g = min(room, rng.randint(1, holes)); seq += [D.PAD] * g; room -= g
                seq.append(t)
            out[b, :len(seq)] = seq
        return out

    if rewrite:  # self-check: d reductions of a depth-d expression (with holes) leave exactly its value
        for dd in (1, 2, 3):
            xs = np.array([B.gen(rng, task, dd) for _ in range(64)], dtype=object)
            xn_ = np.array([e.tokens for e in xs], np.int64); yl = np.array([e.label[0] for e in xs])
            if holes:
                xn_ = add_holes(xn_)
            for _ in range(dd):
                xn_ = reduce_once(xn_)
            body = xn_[:, 1:D.QUERY_START]
            assert ((body != D.PAD).sum(1) == 1).all() and (body.max(1) - D.NUM0 == yl).all(), "reduce_once"

    def sample(d):
        toks, labs = [], []
        while len(toks) < bs:
            e = B.gen(rng, task, d)
            if B.thash(e.tokens) in excl:
                continue
            toks.append(e.tokens); labs.append(e.label)
        return np.array(toks, np.int64), np.array(labs, np.int64)

    def run(x, k, trace=None, v_init=None, p_init=0):
        """Returns final logits and summed auxiliary trace loss."""
        if mask_hops:  # v2-B: hide the hop-count value token (depth comes from k), PAD in its place
            x = x.clone()
            hp = (x == D.HOPS).float().argmax(1) + 1
            x[torch.arange(x.shape[0]), hp] = D.PAD
        if rewrite:
            # state = the expression itself: each iteration re-encodes the current (holey) expression and
            # predicts its one-step reduction token-by-token; train: teacher-forced with true reductions.
            aux, naux = 0.0, 0
            xc = compact(x) if local else x.clone()
            for i in range(k):
                if local:
                    keep = xc != D.PAD
                    ar = torch.arange(D.SEQ_LEN)
                    band = (ar[:, None] - ar[None, :]).abs() <= local
                    band[D.QUERY_START:, :] = True  # query slots read the whole sequence
                    mm = (band[None] & keep[:, None, :]) | torch.eye(D.SEQ_LEN, dtype=torch.bool)[None]
                    mm = mm[:, None]
                    z = m.enc(m.emb(xc), mm)
                else:
                    z, keep, mm = m.encode(xc)
                zo = m.R(z, mm)
                lg = m.decode(zo, mm)
                if i == k - 1:
                    break
                rl = m.rw_head(zo[:, BSL])
                live = xc[:, BSL] != D.PAD
                if trace is not None and m.training:
                    nx = torch.from_numpy(reduce_once(xc.numpy()))
                    tgt = torch.where(live, nx[:, BSL], torch.full_like(nx[:, BSL], D.IGNORE))
                    aux = aux + per_example_ce(rl, tgt).mean(); naux += 1
                    xc = nx
                else:
                    xc = xc.clone()
                    xc[:, BSL] = torch.where(live, rl.argmax(-1), torch.full_like(xc[:, BSL], D.PAD))
                if local:
                    xc = compact(xc)
            return lg, aux, naux
        z, keep, mm = m.encode(x)
        aux, naux = 0.0, 0
        if disc:
            # Counter-free loop: every iteration restarts from the encoder output z0 plus an embedding
            # of the previous discrete state (decoded query slots). Train: teacher-forced with the
            # trace; eval: argmax rollout. `used` marks the answer slots (others stay NULL).
            z0, QS = z, D.QUERY_START
            used = used_slots(x)
            RL["logp"] = torch.zeros(x.shape[0])
            v = torch.full((x.shape[0], D.N_QUERY), NULL, dtype=torch.long) if v_init is None else v_init
            e = m.state_emb(v)
            if mark:  # T2: second state component = "consumed" mark on each word letter (counter-free pointer)
                W0 = 1 + T["kw"]["n"] + 1
                wsl = slice(W0, W0 + D.MAX_WORD)
                isl = (x[:, wsl] == D.ALPHA) | (x[:, wsl] == D.BETA)
                marks = ((isl.long().cumsum(1) <= p_init) & isl).long()
            if annot:
                isop = torch.zeros_like(x[:, BSL], dtype=torch.bool)
                for c in OPS:
                    isop |= x[:, BSL] == c
                ann = torch.full(isop.shape, NULL, dtype=torch.long)
                atr = torch.from_numpy(annot_targets(x.numpy(), k)) if (trace is not None and m.training) else None
            for i in range(k):
                zi = z0.clone()
                zi[:, QS:QS + D.N_QUERY] = zi[:, QS:QS + D.N_QUERY] + e
                if annot:
                    zi[:, BSL] = zi[:, BSL] + m.annot_emb(ann) * isop[..., None]
                    zo = m.R(zi, mm)
                    lg = m.decode(zo, mm)
                    alg = m.annot_head(zo[:, BSL])
                    if atr is not None:
                        if i < k - 1:
                            aux = aux + per_example_ce(alg, atr[:, i]).mean(); naux += 1
                        ann = torch.where(isop, atr[:, i].clamp_min(0), torch.full_like(ann, NULL))
                    else:
                        ann = torch.where(isop, alg.argmax(-1), torch.full_like(ann, NULL))
                    continue
                if mark:
                    zi[:, wsl] = zi[:, wsl] + m.mark_emb(marks) * isl[..., None]
                zo = m.R(zi, mm)
                lg = m.decode(zo, mm)
                if mark:
                    mlg = m.mark_head(zo[:, wsl])
                    if trace is not None and m.training:
                        mt = ((isl.long().cumsum(1) <= p_init + i + 1) & isl).long()
                        if i < k - 1:
                            ml = torch.nn.functional.cross_entropy(mlg.transpose(1, 2), mt, reduction="none")
                            aux = aux + ((ml * isl).sum(1) / isl.sum(1).clamp_min(1)).mean(); naux += 1
                        marks = mt
                    else:
                        marks = mlg.argmax(-1) * isl
                if disc_rl and trace is None and m.training and i < k - 1:
                    # answer-only: sample the intermediate discrete state, REINFORCE with final log-lik
                    dist = torch.distributions.Categorical(logits=lg)
                    sv = dist.sample()
                    RL["logp"] = RL["logp"] + (dist.log_prob(sv) * used).sum(1)
                    v = torch.where(used, sv, torch.full_like(sv, NULL))
                    e = m.state_emb(v)
                    continue
                if disc_st and trace is None and m.training:
                    # answer-only: straight-through one-hot state (hard forward, softmax gradient)
                    soft = torch.softmax(lg, -1)
                    hard = torch.nn.functional.one_hot(lg.argmax(-1), D.NUM_CLASSES).to(soft.dtype)
                    est = (hard - soft.detach() + soft) @ m.state_emb.weight[:D.NUM_CLASSES]
                    e = torch.where(used[..., None], est, m.state_emb.weight[NULL].expand_as(est))
                    continue
                if trace is not None and m.training:
                    if i < k - 1:
                        aux = aux + per_example_ce(lg, trace[:, i]).mean(); naux += 1
                    tv = trace[:, i]
                    v = torch.where(tv == D.IGNORE, torch.full_like(tv, NULL), tv)
                else:
                    v = torch.where(used, lg.argmax(-1), torch.full_like(v, NULL))
                e = m.state_emb(v)
            return lg, aux, naux
        if mname == "U":
            for j, blk in enumerate(m.core.blocks):
                z = blk(z, mm)
                if trace is not None and j < trace.shape[1] - 1 and j < len(m.core.blocks) - 1:
                    aux = aux + per_example_ce(m.decode(z, mm), trace[:, j]).mean(); naux += 1
            return m.decode(z, mm), aux, naux
        r0 = z.pow(2).mean(-1, keepdim=True).sqrt() if renorm else None
        for i in range(k):
            z = m.R(z, mm)
            if loopln:
                z = m.loop_ln(z)
            if renorm:  # v2-B: rescale each token back to its encoder RMS (removes norm-as-counter)
                z = z * (r0 / z.pow(2).mean(-1, keepdim=True).sqrt().clamp_min(1e-6))
            if trace is not None and i < k - 1:
                aux = aux + per_example_ce(m.decode(z, mm), trace[:, i]).mean(); naux += 1
        return m.decode(z, mm), aux, naux

    def evaluate(split, limit=None):
        a = B.load(split, task)
        x, y, d = a["tokens"].astype(np.int64), a["labels"].astype(np.int64), a["difficulty"]
        if limit:
            sel = np.random.default_rng(0).choice(len(x), limit, replace=False)
            x, y, d = x[sel], y[sel], d[sel]
        correct = np.zeros(len(x), bool)
        m.eval()
        with torch.no_grad():
            for dd in np.unique(d):
                idx = np.where(d == dd)[0]
                for i in range(0, len(idx), 256):
                    j = idx[i:i + 256]
                    lg, _, _ = run(torch.from_numpy(x[j]), int(dm * dd))
                    pred = lg.argmax(-1).numpy()
                    msk = y[j] != D.IGNORE
                    correct[j] = ((pred == y[j]) | ~msk).all(1)
        m.train()
        return correct, d

    if spec.get("eval_test"):  # final-table mode: evaluate saved weights on the sealed test splits once
        assert os.environ.get("LVR_OPEN_TEST") == "1"
        m.load_state_dict(torch.load(out / "weights.pt", weights_only=True))
        res = {"name": spec["name"]}
        for sp in ("test_iid", "test_ood") + (("test_far",) if T["far"] else ()):
            c, d = evaluate(sp)
            res[sp] = round(float(c.mean()), 4)
            res[sp + "_by_d"] = {int(v): round(float(c[d == v].mean()), 4) for v in np.unique(d)}
            np.save(out / f"{sp}_correct.npy", c)
        (out / "test_result.json").write_text(json.dumps(res, indent=1))
        rep = REPO / "reports" / "v2_test"
        rep.mkdir(parents=True, exist_ok=True)
        (rep / f"{spec['name']}.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res))
        return
    log = open(out / "log.jsonl", "a")
    t0 = time.time()
    m.train()
    for step in range(step0 + 1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr_at(step / steps, lr)
        d = rng.choice(iid)
        k = int(dm * d) + (rng.randint(0, kextra) if kextra else 0)
        v0, p0, q0 = None, 0, 0
        if premark:  # v2-B (T2): start mid-word: p0 already-consumed (marked) letters, state = array after them
            p0 = rng.randint(0, premark)
        if postfix:  # v2-B (T2): q0 unconsumed letters after the k processed ones; target = state after k steps
            q0 = rng.randint(0, postfix)
        if p0 or q0:
            toks = []
            while len(toks) < bs:
                e_ = B.gen(rng, task, d + p0 + q0)
                if B.thash(e_.tokens) not in excl:
                    toks.append(e_.tokens)
            xn = np.array(toks, np.int64)
            full = B.trace_labels(xn, task, d + p0 + q0)
            yn = full[:, p0 + k - 1].copy()
        else:
            xn, yn = sample(d)
        if forest:  # v2-B (T3 rewrite): some rows become a concatenation of 1-3 trees of depth <= d (one = d);
            # rewrite targets are unchanged (local rule), answer loss is masked for those rows
            for b in range(len(xn)):
                if rng.random() < forest:
                    ds = [d] + [rng.randint(1, d) for _ in range(rng.randint(0, 2))]
                    rng.shuffle(ds)
                    body = []
                    for dd in ds:
                        e_ = B.gen(rng, task, dd)
                        while B.thash(e_.tokens) in excl:  # never put an eval tree in training
                            e_ = B.gen(rng, task, dd)
                        if stray and rng.random() < stray:  # context "operator, then a tree" at any position
                            body.append(rng.choice(sorted(OPS)))
                        body += [int(t) for t in e_.tokens[1:D.QUERY_START] if t != D.PAD]
                    xn[b, 1:D.QUERY_START] = D.PAD
                    xn[b, 1:1 + len(body)] = body
                    yn[b] = D.IGNORE
        if randstr:
            for b in range(len(xn)):
                if rng.random() < randstr:
                    L = rng.randint(3, 20)
                    body = [rng.choice(sorted(OPS)) if rng.random() < 0.45 else D.NUM0 + rng.randrange(T["kw"]["p"])
                            for _ in range(L)]
                    xn[b, 1:D.QUERY_START] = D.PAD
                    xn[b, 1:1 + L] = body
                    yn[b] = D.IGNORE
                    if B.thash(xn[b]) in excl:  # never an eval item (practically impossible; checked anyway)
                        xn[b, 1:1 + L] = D.PAD; xn[b, 1] = D.NUM0
        if holes:
            xn = add_holes(xn)
        if wshift:  # v2-B (T2): shift each word right inside its 16-slot window, so letters occur at every slot
            W0 = 1 + T["kw"]["n"] + 1
            for b in range(len(xn)):
                w = xn[b, W0:W0 + D.MAX_WORD]
                nl = int(((w == D.ALPHA) | (w == D.BETA)).sum())
                r = rng.randint(0, D.MAX_WORD - nl)
                if r:
                    xn[b, W0:W0 + D.MAX_WORD] = np.concatenate([w[nl:nl + r], w[:nl], w[nl + r:]])
        x, y = torch.from_numpy(xn), torch.from_numpy(yn)
        if p0 or q0:
            if p0:
                fv = torch.from_numpy(full[:, p0 - 1])
                v0 = torch.where(fv == D.IGNORE, torch.full_like(fv, NULL), fv)
            tr = torch.from_numpy(full[:, p0:p0 + k])
        else:
            tr = (torch.from_numpy(B.trace_labels(xn, task, k)) if not (annot or rewrite) else torch.zeros(1)) \
                if arm == "trace" else None
        lg, aux, naux = run(x, k, tr, v0, p0)
        pce = per_example_ce(lg, y)
        if forest or randstr:
            vr = (y != D.IGNORE).any(1)
            pce = torch.where(vr, pce, torch.zeros_like(pce))
            loss = pce.sum() / vr.sum().clamp_min(1)
        else:
            loss = pce.mean()
        if disc_rl and tr is None:
            adv = -pce.detach(); adv = adv - adv.mean()
            loss = loss - (adv * RL["logp"]).mean()
        if naux:
            loss = (loss + aux) / (1 + naux)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if step % 500 == 0 or step == steps:
            rec = {"step": step, "loss": round(float(loss.detach()), 4), "s": round(time.time() - t0)}
            for sp in ("dev_iid", "dev_ood"):
                c, _ = evaluate(sp, limit=512)
                rec[sp] = round(float(c.mean()), 4)
            log.write(json.dumps(rec) + "\n"); log.flush()
            torch.save({"model": m.state_dict(), "opt": opt.state_dict(), "step": step,
                        "rng": rng.getstate(), "trng": torch.get_rng_state()}, ck)
    # final dev evaluation (full)
    res = {"spec": spec, "n_params": m.n_params(), "wall_s": round(time.time() - t0)}
    arrays = {}
    for sp in ("dev_iid", "dev_ood") + (("dev_far",) if T["far"] else ()):
        c, d = evaluate(sp)
        arrays[sp] = c; arrays[sp + "_diff"] = d
        res[sp] = round(float(c.mean()), 4)
        res[sp + "_by_d"] = {int(v): round(float(c[d == v].mean()), 4) for v in np.unique(d)}
    np.savez(out / "dev_per_example.npz", **arrays)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps(res, indent=1))
    rep = REPO / "reports" / "v2_runs"
    rep.mkdir(parents=True, exist_ok=True)
    (rep / f"{spec['name']}.json").write_text(json.dumps(res, indent=1))
    ck.unlink(missing_ok=True)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
