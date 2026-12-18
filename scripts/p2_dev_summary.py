#!/usr/bin/env python3
"""Summarise P2 dev searches (reports/prover/p2_protocol.md, Measures/Dev): per policy dir in runs_p2/<dev dir>,
n, solved, verified, applicable-tactic rate 1-err/run, dup rate, mean expansions, share of unsolved searches with a
non-empty frontier, clock cuts. Usage: p2_dev_summary.py [dev_r1]"""
import glob, json, os, sys
D = "/tmp/lvr-spongn/runs_p2/" + (sys.argv[1] if len(sys.argv) > 1 else "dev_r1")
print(f"{'policy':34s} {'done':>4s} {'n':>4s} {'solv':>4s} {'ver':>4s} {'appl%':>6s} {'dup%':>5s} {'exp':>5s} {'front%':>6s} {'clock':>5s}")
for d in sorted(os.listdir(D)):
    R = [json.loads(l) for f in glob.glob(f"{D}/{d}/results_*.jsonl") for l in open(f)]
    if not R: continue
    run = sum(r["stats"]["run"] for r in R); err = sum(r["stats"]["err"] for r in R)
    cand = sum(r["stats"]["cand"] for r in R); dup = sum(r["stats"]["dup"] for r in R)
    uns = [r for r in R if not r["solved"]]
    fr = sum(r["stats"]["frontier"] > 0 for r in uns)
    clock = sum(r["s"] >= 120 for r in R)
    print(f"{d:34s} {'Y' if os.path.exists(f'{D}/{d}/DONE') else '-':>4s} {len(R):4d} {sum(r['solved'] for r in R):4d} "
          f"{sum(bool(r.get('verified')) for r in R):4d} {100*(1-err/max(run,1)):6.1f} {100*dup/max(cand,1):5.1f} "
          f"{sum(r['exp'] for r in R)/len(R):5.1f} {100*fr/max(len(uns),1):6.1f} {clock:5d}")
