#!/usr/bin/env python3
"""Stage-1 (and stage-2) prover tables: per arm, mean and per-seed values on the test cells.

Reads /tmp/lvr-spongn/runs_prover/<prefix>_<ARM>_s<seed>/{result.json, search_test.json, verify*.json} and
runs_prover/baseline_search/result_test.json. Writes a markdown report to stdout.
Usage: analyze_prover_s1.py [--prefix s1] [--arms TXT,GR,GRloop,GR14,R0]"""
import argparse
import json
from pathlib import Path

RUNS = Path("/tmp/lvr-spongn/runs_prover")
CELLS = ["n6d2", "n6d4", "n6d6", "n6d8", "n6d10", "n7d4", "n7d6", "n8d4", "n8d6", "n10d4"]
SEEDS = (17, 18, 19)


def load(prefix, arm):
    out = {}
    for s in SEEDS:
        d = RUNS / f"{prefix}_{arm}_s{s}"
        if (d / "result.json").exists():
            r = json.loads((d / "result.json").read_text())
            for extra in ("search_test.json",):
                if (d / extra).exists():
                    r.setdefault("test", {}).update(json.loads((d / extra).read_text()))
            for vf in ("verify.json",):
                if (d / vf).exists():
                    r["verify"] = json.loads((d / vf).read_text())
            out[s] = r
    return out


def fmt(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "–"
    m = 100 * sum(vals) / len(vals)
    return f"{m:.0f} ({'/'.join(f'{100 * v:.0f}' for v in vals)})" if len(vals) > 1 else f"{m:.0f}"


def table(title, prefix, arms, metric, note=""):
    print(f"\n### {title}\n")
    if note:
        print(note + "\n")
    print("| arm | " + " | ".join(CELLS) + " |")
    print("|---|" + "---|" * len(CELLS))
    for arm in arms:
        R = load(prefix, arm)
        if not R:
            continue
        row = []
        for c in CELLS:
            row.append(fmt([R[s]["test"].get(f"test_{c}_{metric}") for s in SEEDS if s in R]))
        print(f"| {arm} (n={len(R)}) | " + " | ".join(row) + " |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="s1")
    ap.add_argument("--arms", default="TXT,GR,GRloop,GR14,R0")
    ap.add_argument("--budgets", default="16,64,256,1024")
    a = ap.parse_args()
    arms = a.arms.split(",")
    print(f"## Results: prefix `{a.prefix}` (test sets, 500 goals per cell; mean over seeds, per-seed in brackets 17/18/19)")
    print("\nTraining range: n 4..6 atoms, proof depth d ≤ 6. Cells n6 d8/d10 and n ≥ 7 are outside it.")
    print("\n### Costs\n\n| arm | params | train s (per seed) | block applications |\n|---|---|---|---|")
    for arm in arms:
        R = load(a.prefix, arm)
        if R:
            r0 = next(iter(R.values()))
            sp = r0["spec"]
            ba = 14 if sp["arm"] == "GRloop" or sp.get("nb") == 14 else 4
            print(f"| {arm} | {r0['n_params'] / 1e6:.2f}M | {'/'.join(str(R[s]['train_s']) for s in SEEDS if s in R)} | {ba} |")
    table("Greedy decoding: proof found (`solve`, ≤ 2d+4 steps)", a.prefix, arms, "solve")
    table("Greedy decoding: optimal-length proof (`opt`)", a.prefix, arms, "opt")
    table("Beam 4 over legal moves: optimal-length proof found", a.prefix, arms, "beam4_opt")
    for B in a.budgets.split(","):
        table(f"Neural best-first search, budget {B} expansions: solved", a.prefix, arms, f"NBF_B{B}_solve")
    bp = RUNS / "baseline_search/result_test.json"
    if bp.exists():
        b = json.loads(bp.read_text())
        print("\n### Non-neural search baselines (same test sets): solved / optimal-length\n")
        print("| method | " + " | ".join(CELLS) + " |\n|---|" + "---|" * len(CELLS))
        for m in ("BFS", "GBFh"):
            for B in (16, 64, 256, 1024, 4096):
                cells = [f"{100 * b[f'test_{c}_{m}_B{B}_solve']:.0f}/{100 * b[f'test_{c}_{m}_B{B}_opt']:.0f}" for c in CELLS]
                print(f"| {m} B={B} | " + " | ".join(cells) + " |")
    print("\n### Lean verification\n")
    print("| arm | REPL replay of greedy proofs: ok/tried (all cells, all seeds) | independent `lake env lean` check of best-first proofs: verified/claimed |")
    print("|---|---|---|")
    for arm in arms:
        R = load(a.prefix, arm)
        if not R:
            continue
        ok = tried = 0
        for r in R.values():
            for c in CELLS:
                t = r["test"].get(f"test_{c}_lean_tried") or 0
                o = r["test"].get(f"test_{c}_lean_ok")
                tried += t; ok += round((o or 0) * t)
        v = [r["verify"] for r in R.values() if "verify" in r]
        vs = f"{sum(x['verified'] for x in v)}/{sum(x['claimed'] for x in v)}" if v else "–"
        print(f"| {arm} | {ok}/{tried} | {vs} |")


if __name__ == "__main__":
    main()
