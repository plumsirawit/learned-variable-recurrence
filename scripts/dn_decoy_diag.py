#!/usr/bin/env python3
"""Diagnostic for the denoising pilot's ceiling (not a rescue run; no training). Tests the suspected shortcut:
in C-ADD training and panels every long run of digit pairs summing to 9 is preceded by a carry generator (chain
forcing), so a local rule "long 9-run => carry" is always right. Decoy items have a 9-run of length k preceded by a
NON-generating pair (sum <= 8), so the correct output digits in the run are 9, not 0. Matched positives have the
same run preceded by a generator. Fixed seed 2026122199 (dev only). Blind inference, CPU, existing checkpoints."""
import json, random, sys
from pathlib import Path
import numpy as np, torch
sys.argv_saved = sys.argv; sys.argv = [sys.argv[0]]
import importlib.util
spec = importlib.util.spec_from_file_location("dn", str(Path(__file__).parent / "dn_pilot.py")); dn = importlib.util.module_from_spec(spec); spec.loader.exec_module(dn)
sys.argv = sys.argv_saved
torch.set_num_threads(8)


def item(rng, n, k, decoy):
    a = [rng.randrange(10) for _ in range(n)]; b = [rng.randrange(10) for _ in range(n)]
    s = rng.randrange(1, n - k)                              # pair s-1 decides; run s .. s+k-1 sums to 9
    x = rng.randrange(0, 9) if decoy else rng.randrange(1, 10)
    a[s - 1], b[s - 1] = (x, rng.randrange(0, 9 - x)) if decoy else (9, x)   # decoy: sum <= 8, positive: sum >= 10
    if decoy and s - 1 > 0:                                  # make sure no carry arrives into pair s-1 matters: sum<=8 => no carry out
        pass
    for i in range(s, s + k):
        a[i] = rng.randrange(10); b[i] = 9 - a[i]
    a, b = a + [0], b + [0]
    tot = int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
    return a, b, [int(c) for c in str(tot).zfill(n + 1)[::-1]]


rng = random.Random(2026122199); out = {}
sets = {f"{'decoy' if dc else 'pos'}_k{k}": [item(rng, 16, k, dc) for _ in range(300)] for dc in (1, 0) for k in (3, 6, 10)}
for run in sys.argv[1:]:
    run = Path(run); sp = json.loads((run / "result.json").read_text())["spec"]
    m = dn.Net(sp["d"], sp["J"]); m.load_state_dict(torch.load(run / "weights.pt", map_location="cpu")); m.eval()
    res = {}
    for name, exs in sets.items():
        r = dn.evaluate(m, exs, torch.device("cpu"), reads=(1, 2, 4, 8, 16), seed=5, reset_mem=sp["arm"] == "C")
        res[name] = {u: round(v, 3) for u, v in r["em"].items()}
    out[run.name] = res; print(run.name, json.dumps(res), flush=True)
Path("reports/science_v2/denoising_pilot_decoy_diag.json").write_text(json.dumps(out, indent=1) + "\n")
