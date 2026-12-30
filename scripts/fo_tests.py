#!/usr/bin/env python3
"""CPU checks for fo_train.py (followons F1-F3). Run with CUDA hidden:
  CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 python scripts/fo_tests.py
1. defaults: fo_train == pd_tacgen.py train, bit-identical weights (R-LN-inj and dense D4)
2. goal_loss sum/all, augment, muon, warmdown: run, finite, differ from the baseline
3. lr schedule values (warmdown flat / linear end) and batchify_fo goal targets."""
import json
import subprocess
import sys
from pathlib import Path

import torch

PY = sys.executable
S = Path(__file__).resolve().parent
ROOT = Path("/tmp/lvr-spongn/runs_m4")
BASE = {"seed": 1, "track": "auto", "steps": 12, "bs": 8, "d": 64, "L": 4, "h": 4, "ffn": 128, "lr": 1e-3,
        "warmup": 4, "eval_every": 12, "device": "cpu", "goal_max": 128}
R = dict(BASE, pd="inj", loop={"pre": 1, "core": 2, "coda": 1, "r": 3, "ln": True})
D = dict(BASE)


def run(script, sp, extra=()):
    a = [PY, str(S / script)] + list(extra) + [json.dumps(sp)]
    p = subprocess.run(a, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-3000:]
    return torch.load(ROOT / sp["name"] / "weights.pt"), json.loads((ROOT / sp["name"] / "result.json").read_text())


def same(a, b):
    return a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)


def main():
    res = {}
    for tag, sp in (("rinj", R), ("d4", D)):
        wa, _ = run("pd_tacgen.py", dict(sp, name=f"fotest_{tag}_ref"), ["train"])
        wb, rb = run("fo_train.py", dict(sp, name=f"fotest_{tag}_fo"))
        res[f"identical_{tag}"] = same(wa, wb)
        assert res[f"identical_{tag}"], f"defaults not bit-identical ({tag})"
        for k, v in (("goal_sum", {"goal_loss": "sum"}), ("goal_all", {"goal_loss": "all"}),
                     ("augment", {"augment": {"p": 0.5}}), ("muon", {"optim": "muon", "muon_lr": 0.02}),
                     ("warmdown", {"sched": "warmdown"})):
            w, r = run("fo_train.py", dict(sp, name=f"fotest_{tag}_{k}", **v))
            fin = all(torch.isfinite(x).all() for x in w.values())
            res[f"{k}_{tag}"] = {"finite": bool(fin), "differs": not same(wa, w),
                                 "dev_nll": r["final"]["dev_nll_char"], "sup": [r["final"]["sup_tac"], r["final"]["sup_goal"]]}
            assert fin and not same(wa, w), (k, tag)
        res[f"base_dev_nll_{tag}"] = rb["final"]["dev_nll_char"]
    sys.argv = [sys.argv[0], json.dumps(dict(R, name="fotest_unit"))]
    sys.path.insert(0, str(S))
    import fo_train as FO
    sp = {"sched": "warmdown"}
    w, c = FO.lr_factors(sp, 350, 1000, 100); assert (w, c) == (1.0, 1.0)
    w, c = FO.lr_factors(sp, 1000, 1000, 100); assert abs(c - 0.1) < 1e-12
    w, c = FO.lr_factors(sp, 675, 1000, 100); assert abs(c - 0.55) < 1e-9
    exs = [([5, 6, 7, 1, 8, 9, 2], 4), ([1, 8, 2], 1)]
    ids, tt, tg = FO.batchify_fo(exs, torch.device("cpu"), "sum")
    assert tt[0].tolist()[:6] == [-100, -100, -100, 8, 9, 2] and tg[0].tolist()[:3] == [6, 7, 1], (tt, tg)
    assert (tg[1] == -100).all() and tt[1].tolist()[:2] == [8, 2]
    res["unit"] = "ok"
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
