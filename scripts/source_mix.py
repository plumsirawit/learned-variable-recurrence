#!/usr/bin/env python3
"""Epoch-capped temperature source mix (Science check for the January prereg; Eagle prep note §2.5).
w_s proportional to C_s^alpha, subject to w_s * T <= cap * C_s (at most `cap` passes over source s), solved by
water-filling: capped sources are fixed at cap*C_s/T and the remainder is redistributed over the uncapped ones in
proportion to C_s^alpha, repeated until no uncapped source exceeds its cap.
Input: JSON {source: unique supervised (tactic+EOS) chars} for the permissive configs. Aggregates only.
Usage: source_mix.py counts.json --T 3.3e9 [--alpha 0.75] [--cap 6] [--compare 'goedel_v2=64.5,...']
Prints weights, chars drawn, implied passes, and (with --compare) the difference to a proposed weight map."""
import argparse, json

ap = argparse.ArgumentParser(); ap.add_argument("counts"); ap.add_argument("--T", type=float, required=True)
ap.add_argument("--alpha", type=float, default=0.75); ap.add_argument("--cap", type=float, default=6.0)
ap.add_argument("--compare", default="")
a = ap.parse_args()
C = {k: float(v) for k, v in json.load(open(a.counts)).items() if float(v) > 0}
assert sum(C.values()) * a.cap >= a.T, "infeasible: total unique chars x cap < T (every source would exceed the cap)"
capped, w = set(), {}
while True:
    rest = 1.0 - sum(a.cap * C[s] / a.T for s in capped)
    free = [s for s in C if s not in capped]; z = sum(C[s] ** a.alpha for s in free)
    w = {s: a.cap * C[s] / a.T for s in capped}
    w.update({s: rest * C[s] ** a.alpha / z for s in free})
    over = [s for s in free if w[s] * a.T > a.cap * C[s] * (1 + 1e-12)]
    if not over: break
    capped |= set(over)
cmp = {k: float(v) / 100 for k, v in (x.split("=") for x in a.compare.split(",") if x)}
print(f"T = {a.T:.3g} chars, alpha = {a.alpha}, cap = {a.cap} passes, unique total = {sum(C.values()):.4g}")
print(f"{'source':24s} {'unique':>12s} {'weight %':>9s} {'drawn':>12s} {'passes':>7s} {'capped':>6s}" + ("  proposed %  diff" if cmp else ""))
for s in sorted(C, key=lambda s: -w[s]):
    line = f"{s:24s} {C[s]:12.4g} {100 * w[s]:9.2f} {w[s] * a.T:12.4g} {w[s] * a.T / C[s]:7.2f} {'yes' if s in capped else '':>6s}"
    if cmp: line += f"  {100 * cmp.get(s, 0):9.2f}  {100 * (cmp.get(s, 0) - w[s]):+6.2f}"
    print(line)
if cmp:
    print("proposed map implies passes:", {s: round(cmp[s] * a.T / C[s], 2) for s in cmp if s in C},
          "| sum of proposed weights:", round(100 * sum(cmp.values()), 2))
