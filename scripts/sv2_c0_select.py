#!/usr/bin/env python3
"""Science v2 C0 lr selection (C_design §0.3: >= 3 lr points, own selection on the dev NLL subset).

Usage:
  sv2_c0_select.py extend   -> after the 2-point grid: writes configs/sv2_c0_lr3.jsonl, one extra lr per family
                               beyond the winning edge (x sqrt(10): 1e-3 -> 3e-3, 3e-4 -> 1e-4).
  sv2_c0_select.py seed2    -> after the 3-point grid: writes configs/sv2_c0_seed2.jsonl (best lr, seed 2) and
                               reports/science_v2/c0_lr_selection.json (all points, winner, edge flag).
Selection key: final dev_nll_char (lower is better). Families: D4, D8, R, G4.
"""
import json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RUNS = Path("/tmp/lvr-spongn/runs_m4")
FAM = ["D4", "D8", "R", "G4"]


def specs(path):
    return [json.loads(l) for l in open(REPO / path) if l.strip()]


def fam(name):
    return name.split("_")[1]


def results():
    out = {}
    for f in ("configs/sv2_c0_lrsel.jsonl", "configs/sv2_c0_lr3.jsonl"):
        if not (REPO / f).exists():
            continue
        for s in specs(f):
            r = RUNS / s["name"] / "result.json"
            if r.exists():
                d = json.loads(r.read_text())
                out.setdefault(fam(s["name"]), {})[s["lr"]] = (d["final"]["dev_nll_char"], s)
    return out


def main():
    mode = sys.argv[1]
    res = results()
    if mode == "extend":
        lines = []
        for f in FAM:
            pts = res[f]
            assert len(pts) == 2, (f, pts.keys())
            best = min(pts, key=lambda lr: pts[lr][0])
            new = 3e-3 if best == max(pts) else 1e-4
            s = dict(pts[best][1]); s["compile"] = True; s["lr"] = new; s["name"] = f"sv2c0_{f}_lr{new:g}_s1"
            lines.append(json.dumps(s))
            print(f, {k: v[0] for k, v in pts.items()}, "->", new)
        (REPO / "configs/sv2_c0_lr3.jsonl").write_text("\n".join(lines) + "\n")
    elif mode == "seed2":
        lines, rep = [], {}
        for f in FAM:
            pts = res[f]
            assert len(pts) == 3, (f, pts.keys())
            best = min(pts, key=lambda lr: pts[lr][0])
            edge = best in (min(pts), max(pts))
            s = dict(pts[best][1]); s["compile"] = True; s["seed"] = 2; s["name"] = f"sv2c0_{f}_lr{best:g}_s2"
            lines.append(json.dumps(s))
            rep[f] = {"nll_by_lr": {f"{k:g}": v[0] for k, v in sorted(pts.items())}, "best_lr": best,
                      "best_at_edge": edge, "s1": pts[best][1]["name"], "s2": s["name"]}
            print(f, rep[f])
        (REPO / "configs/sv2_c0_seed2.jsonl").write_text("\n".join(lines) + "\n")
        (REPO / "reports/science_v2/c0_lr_selection.json").write_text(json.dumps(rep, indent=1) + "\n")
    else:
        sys.exit("mode: extend | seed2")


if __name__ == "__main__":
    main()
