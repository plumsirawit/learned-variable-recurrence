#!/usr/bin/env python3
"""M1 consistency check: every Python move in lvr/prover_ac.py must match Lean exactly (same resulting goal),
and an optimal path must close the goal in exactly d rewrites."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import prover_ac as A  # noqa: E402
from lvr.lean_repl import Repl  # noqa: E402

rng = random.Random(1)
r = Repl()
n_mv = n_ok = n_paths = n_paths_ok = 0
bad = []
for trial in range(60):
    n = rng.randint(3, 7); d = rng.randint(1, 6)
    s = A.sample_pair(rng, n, d)
    if s is None:
        continue
    u, t, dist = s
    ps, g = r.start_goal(A.statement(u, t, n))
    assert ps is not None, g
    # 1) every legal move from u matches Lean's resulting goal
    for a, v in A.moves(u):
        res = r.tactic(ps, A.tactic(u, a)); n_mv += 1
        if v == t:
            ok = res.get("proofStatus") == "Completed"
        else:
            ok = "goals" in res and res["goals"] and res["goals"][0].split("⊢ ")[-1] == f"{A.render(v)} = {A.render(t)}"
        n_ok += ok
        if not ok and len(bad) < 5:
            bad.append((A.render(u), A.tactic(u, a), A.render(v), res))
    # 2) an optimal path closes the goal in exactly d steps
    n_paths += 1; cur, st, steps = u, ps, 0
    while cur != t:
        a, v = A.optimal(cur, dist)[0]
        res = r.tactic(st, A.tactic(cur, a)); steps += 1
        if "error" in res:
            break
        st, cur = res["proofState"], v
    n_paths_ok += cur == t and res.get("proofStatus") == "Completed" and steps == d
print(f"moves matching Lean: {n_ok}/{n_mv}; optimal paths closing in exactly d: {n_paths_ok}/{n_paths}")
for b in bad:
    print("MISMATCH", b)
