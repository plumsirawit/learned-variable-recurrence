# v2-D1 conclusions: pancake sorting (n = 9), loop vs stack policies

Completed 2026-12-14 17:41 CET: 24/24 runs on CPU. Tables: `reports/v2D/results_d1.md`. Preregistration:
`reports/preregistration_v2D1.md`.

## Verdicts (d = 9, greedy optimal-solve rate `opt`, seed means)

| variant | S4 (1.95M, 4 apps) | L3 (1.95M, 8) | L6 (1.95M, 14) | S14 (6.8M, 14) | H5a | H5b | H5c |
|---|---|---|---|---|---|---|---|
| D1a (train d ≤ 6) | 81.9 | 83.3 | 82.7 | 82.2 | FAIL (+0.8) | PASS | FAIL (−7) |
| D1b (train d ≤ 4) | 24.9 | 25.3 | 24.0 | 26.7 | FAIL (−0.9) | PASS | PASS (−1) |

- **H5a (recurrence helps decisions): FAIL.** At equal parameters, 3 or 6 shared-weight iterations are
  indistinguishable from a 4-block stack: all arms are within 1.5 points at every distance in both
  variants.
- **H5b (parameter efficiency at matched compute): PASS, but vacuously.** L6 equals S14, and so does S4,
  with 3.5× fewer parameters and 3.5× less compute. On this task neither depth nor parameters past S4 buy
  anything.
- **H5c (test-time iteration): FAIL.** Doubling T at test costs 6–7 points in D1a. The 1-point drop in
  D1b is near the floor.
- **H5d (exploratory): search beats internal iteration by a wide margin.** S4 with beam 4 (16 block
  applications per depth step) reaches 95.9% at d = 9 against 82.7% for L6 greedy (14). In D1b it reaches
  42.3% against 24.0%. A beam over the cheap policy is worth more than any amount of extra shared-weight
  computation inside each decision.

## Interpretation

On pancake sorting, the difficulty is not per-decision computation. Every body learns essentially the same
policy: about 92% per-decision accuracy at d = 9 in D1a, with errors compounding over 9 flips. Distance
extrapolation (D1b, trained on d ≤ 4) degrades identically for every arm. This is consistent with D2a. A
fixed number of extra iterations is not an "input-dependent amount of computation": the network does not
learn to use iterations beyond those it was trained with, and more of them hurt. Where extra compute
helped (beam, here; expert iteration in the D2b pilot), it came from **external, verifiable search over
discrete states**, not from more continuous recurrence.

This preserves a negative result for the original LVR claim in its continuous-iteration form on decision
tasks. It does not test the discrete-state, learned-halting form (v2-B/v2-C), which is the form that
worked for algorithm execution.

## Costs (D1a, CPU)

| arm | params | block apps per decision | train time (loaded CPU) | ms per item, d = 9 |
|---|---|---|---|---|
| S4 | 1.95M | 4 | 1916 s | 38 |
| L3 | 1.95M | 8 | 5212 s | 70 |
| L6 | 1.95M | 14 | 9370 s | 132 |
| S14 | 6.83M | 14 | 6393 s | 141 |

The reference is BFS lookup: exact, microseconds per state, with a 362,880-state table built once.
