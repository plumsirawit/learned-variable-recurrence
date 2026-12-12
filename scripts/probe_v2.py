#!/usr/bin/env python3
"""v2 benchmark learnability probe (exploratory, CPU): train U on ONE task variant with
on-the-fly generated data.  Batch 32 x 6,000 updates = one task's share of the multitask
U budget (spec 7.1).  Evaluates held-out IID / OOD examples by difficulty.
    python scripts/probe_v2.py '{"name": "t1_n8", "task": 1, "kw": {"n": 8}, "iid": [1,4], "ood": [5,7]}'
Results -> $LVR_STORE/probe/<name>.json (+ .log)."""
import json
import math
import random
import sys
import time
from pathlib import Path
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""  # CPU-only: never create a CUDA context on the shared GPU

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import ROOT  # noqa: E402
from lvr.training import exact_match, lr_at, per_example_ce  # noqa: E402


def main():
    spec = json.loads(sys.argv[1])
    torch.set_num_threads(spec.get("threads", 8))
    torch.manual_seed(17)
    out_dir = ROOT / "probe"
    out_dir.mkdir(parents=True, exist_ok=True)
    gen = D.GEN[spec["task"]]
    kw = spec.get("kw", {})
    iid = range(spec["iid"][0], spec["iid"][1] + 1)
    ood = range(spec["ood"][0], spec["ood"][1] + 1)
    r_train, r_eval = random.Random(1), random.Random(2)

    def shift_t2(rng, toks):
        """T2 positional augmentation: move the word to a random offset inside the word window
        (PADs before it), so every word slot is seen during training."""
        n = kw.get("n", D.N_PERM)
        mw = kw.get("max_word", D.MAX_WORD)
        head, win = toks[:1 + n + 1], toks[1 + n + 1:1 + n + 1 + mw]
        word = [c for c in win if c != D.PAD]
        off = rng.randrange(0, mw - len(word) + 1)
        win2 = [D.PAD] * off + word + [D.PAD] * (mw - len(word) - off)
        return head + win2 + toks[1 + n + 1 + mw:]

    def batch(rng, diffs, n, train=False):
        if train and spec.get("n_choices"):
            ex = [gen(rng, rng.choice(list(diffs)), **dict(kw, n=rng.choice(spec["n_choices"]))) for _ in range(n)]
        else:
            ex = [gen(rng, rng.choice(list(diffs)), **kw) for _ in range(n)]
        if train and spec.get("t2_offset") and spec["task"] == 2:
            for e in ex:
                e.tokens = shift_t2(rng, e.tokens)
        return (torch.tensor([e.tokens for e in ex]), torch.tensor([e.label for e in ex]),
                torch.tensor([e.difficulty for e in ex]))

    ev = {"iid": batch(r_eval, iid, 1024), "ood": batch(r_eval, ood, 1024)}
    mname = spec.get("model", "U")
    m = build(dict(MODEL_CFGS[mname], pos=spec.get("pos", "sin")))
    # Gate I "oracle depth" probe: loop k = depth_mult * difficulty (one difficulty per batch)
    dm = spec.get("depth_mult", 1)

    inject = spec.get("inject", False)

    def rstep(z, z0, mm):
        return m.R(z + z0, mm) - z0 if inject else m.R(z, mm)

    def fwd(x, d=None):
        if mname == "U":
            return m(x)
        z, keep, mm = m.encode(x)
        z0 = z
        for _ in range(int(dm * d)):
            z = rstep(z, z0, mm)
        return m.decode(z, mm)

    use_trace = spec.get("trace", False)

    def trace_labels(x, k):
        """[B, k, 8] per-iteration targets: T1 vertex after t hops; T2 array after t letters."""
        B = x.shape[0]
        out = torch.full((B, k, D.N_QUERY), D.IGNORE, dtype=torch.long)
        xl = x.tolist()
        for b in range(B):
            t = xl[b]
            if spec["task"] == 1:
                n = (t.index(D.START) - 1) // 2
                succ = [t[1 + 2 * v + 1] - D.NUM0 for v in range(n)]
                v = t[1 + 2 * n + 1] - D.NUM0
                for i in range(k):
                    v = succ[v]; out[b, i, 0] = v
            elif spec["task"] == 2:
                n = kw.get("n", D.N_PERM)
                arr = [t[1 + j] - D.NUM0 for j in range(n)]
                word = [c for c in t[1 + n + 1:1 + n + 1 + kw.get("max_word", D.MAX_WORD)] if c in (D.ALPHA, D.BETA)]
                for i in range(k):
                    arr = D.apply_word(arr, "a" if word[i] == D.ALPHA else "b")
                    out[b, i, :n] = torch.tensor(arr)
            else:
                raise NotImplementedError("trace only for T1/T2")
        return out

    full = spec.get("trace_full", False)

    def word_shift_labels(x, k):
        """T2 full-state trace: at iteration i (1-based) word slot j holds letter j+i of the
        word (class 0 alpha / 1 beta) or class 2 if past the end. [B, k, MW]"""
        n = kw.get("n", D.N_PERM); mw = kw.get("max_word", D.MAX_WORD)
        w = x[:, 1 + n + 1:1 + n + 1 + mw]
        cls = torch.full_like(w, 2); cls[w == D.ALPHA] = 0; cls[w == D.BETA] = 1
        out = torch.full((x.shape[0], k, mw), 2, dtype=torch.long)
        if full == "consume":          # in place: the first i letters (left to right) become PAD
            is_l = (cls < 2)
            rank = torch.cumsum(is_l.long(), 1)              # 1-based letter index at letter slots
            for i in range(1, k + 1):
                out[:, i - 1] = torch.where(is_l & (rank > i), cls, torch.full_like(cls, 2))
            return out
        for i in range(1, k + 1):
            out[:, i - 1, :mw - i] = cls[:, i:]
        return out

    def trace_loss(x, k):
        z, keep, mm = m.encode(x)
        z0 = z
        tl = trace_labels(x, k)
        tot = 0.0
        if full:
            wl = word_shift_labels(x, k)
            n = kw.get("n", D.N_PERM); mw = kw.get("max_word", D.MAX_WORD)
        for i in range(k):
            z = rstep(z, z0, mm)
            tot = tot + per_example_ce(m.decode(z, mm), tl[:, i]).mean()
            if full:
                allz = m.readout(m.ln_f(m.dec(z, mm)))[:, 1 + n + 1:1 + n + 1 + mw]
                tot = tot + torch.nn.functional.cross_entropy(allz.reshape(-1, allz.shape[-1]).float(), wl[:, i].reshape(-1))
        return tot / k

    def fwd_eval(xe, de):
        if mname == "U":
            return m(xe)
        out = None
        for d in de.unique():
            idx = de == d
            lg = fwd(xe[idx], int(d))
            if out is None:
                out = torch.zeros((len(xe),) + lg.shape[1:], dtype=lg.dtype)
            out[idx] = lg
        return out
    opt = torch.optim.AdamW(m.parameters(), lr=spec.get("lr", 3e-4), betas=(0.9, 0.95), weight_decay=0.01)
    steps, bs = spec.get("steps", 6000), spec.get("bs", 32)
    hist, t0 = [], time.time()
    for step in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr_at(step / steps, spec.get("lr", 3e-4))
        if mname == "U":
            x, y, _ = batch(r_train, iid, bs, train=True)
            lg = fwd(x)
        else:
            tl_rng = range(spec["train_lens"][0], spec["train_lens"][1] + 1) if spec.get("train_lens") else iid
            dsel = r_train.choice(list(tl_rng))
            x, y, _ = batch(r_train, [dsel], bs, train=True)
            kk = min(dsel, spec.get("k_max_train", 10 ** 9))
            lg = fwd(x, dsel) if not use_trace else None
        loss = per_example_ce(lg, y).mean() if lg is not None else trace_loss(x, int(dm * kk))
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if step % 500 == 0 or step == steps:
            rec = {"step": step, "loss": float(loss.detach()), "s": round(time.time() - t0)}
            with torch.no_grad():
                for k, (xe, ye, de) in ev.items():
                    em = exact_match(fwd_eval(xe, de), ye).float()
                    rec[k] = round(float(em.mean()), 4)
                    rec[f"{k}_by_d"] = {int(d): round(float(em[de == d].mean()), 3) for d in de.unique()}
            hist.append(rec)
            with open(out_dir / f"{spec['name']}.log", "a") as f:
                f.write(json.dumps(rec) + "\n")
    if spec.get("save"):
        torch.save(m.state_dict(), out_dir / f"{spec['name']}.pt")
    (out_dir / f"{spec['name']}.json").write_text(json.dumps({"spec": spec, "hist": hist}, indent=1))


if __name__ == "__main__":
    main()
