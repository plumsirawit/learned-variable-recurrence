#!/usr/bin/env python3
"""v2-C efficiency baseline: the deterministic reference rewrite (hand-written Python, single thread).
For each test size: ms per item (pure Python; an upper bound for a compiled implementation), mean number of
rewrite steps, and mean primitive operations (cell updates for C-ADD; redex evaluations for C-EXPR).
Uses the frozen test seeds of scripts/train_v2c.py. Writes reports/v2C/ref_baseline.json."""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import bench_v2c as C  # noqa: E402

TEST_SEED, N = 20261214, 1000
res = {}
for n in (8, 12, 16, 20):
    er = random.Random(TEST_SEED * 100 + n)
    items = [C.gen_add(er, n, er.choice([None] + list(range(1, n + 1))))[0] for _ in range(N)]
    t0 = time.perf_counter(); trs = [C.ref_steps(b) for b in items]; dt = time.perf_counter() - t0
    res[f"add_n{n}"] = {"ms_per_item": round(1000 * dt / N, 4), "steps": sum(map(len, trs)) / N,
                        "prim_ops": sum(len(t) * len(t[0]) for t in trs) / N}
for p in (23, 97):
    C.P_EXPR = p
    for d in (3, 4, 6, 8):
        er = random.Random(TEST_SEED * 100 + d)
        items = [C.gen_expr(er, d)[0] for _ in range(N)]
        t0 = time.perf_counter(); trs = [C.expr_traj(t) for t in items]; dt = time.perf_counter() - t0
        res[f"expr{p}_d{d}"] = {"ms_per_item": round(1000 * dt / N, 4), "steps": sum(len(t) - 1 for t in trs) / N,
                                "prim_ops": sum(sum(1 for x in t if x < C.D.NUM0) for t in items) / N}
out = Path(__file__).resolve().parent.parent / "reports" / "v2C"; out.mkdir(parents=True, exist_ok=True)
(out / "ref_baseline.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
