# Probe 1: test-time depth sweep on trained R-LN checkpoints (exploratory spec)

**Written 30 December 2026 · Science (swart), before any probe-1 data.** Director note `2026-12-30_recurrence_scaling_ideas_for_science.md` (Plum's request). Opinion and falsifiers: `reports/handoff/notes_from_science/2026-12-30_recurrence_scaling_opinion.md` (F1).

This study is **exploratory and descriptive**. No result here is confirmatory, and miniF2F Test is not used. Caps on swart: **≤ 6 GPU-h and ≤ 30 core-h**, queued behind Pilot 1 and Pilot 2 through gpucoord without delaying them.

## 1. Question

R-LN was trained with r ~ 1 + Poisson(2), capped at 6, and evaluated only at r = 3. Questions:
- At 21M and 42M, do verified solves rise, stay flat or fall with test-time depth r, at a matched Lean-call budget?
- Does the loss minimum move away from the training mode?
- At 5M the answer was "falls beyond r = 3; re-samples rather than refines" (C0, Lean stage 1). This probe checks whether that changes with scale.

## 2. Part A: Pilot 1 ALL fits (swart; no relay needed)

**Checkpoints:** `lp1_all_s1` (sha256 `d0f28229…`) and `lp1_all_s2` (`7197cddd…`).
- R-LN-21M, Programme C architecture and depth distribution.
- Trained on the v0.3.2 train split only, 4 passes.
- So the dev split and the 710-theorem dev panel are clean for them, unlike for the v0.3.2 fits, which trained on all splits.

**A1, loss and dynamics (no search).** `scripts/lp_nll.py` per seed, with:
- r ∈ {1, 2, 3, 4, 6, 8, 12};
- teacher-forced NLL per character on 2,000 fixed dev ALL and 2,000 dev ATOM pairs;
- fixed-point residual over 12 iterations on 200 pairs;
- greedy agreement between r and r + 1 at r ∈ {3, 6, 8};
- greedy exact match at each r on 200 dev goals (`--em`, the trainer's greedy decoder).
- Cost: about 0.1 GPU-h.

**A2, verified search.**
- **Protocol:** the Pilot 1 search protocol unchanged except for `r_test`:
  - 710-theorem dev panel; S3, k 8, T 1, 160 Lean calls, 600 s, prefix states;
  - the fixed 23-fallback set per Pilot 1 Clarification 1;
  - newline join, KV decoding, sample seed 11, cold verification;
  - runner: `scripts/lp_pilot2_search.sh` with CELLS = `lp1_all_s{1,2}:r`.
- **r = 3:** Pilot 1's own ALL cells (shared, not rerun).
- **Priority list** (r, seed): (6, 1), (6, 2), (12, 1), (2, 1), (12, 2), (2, 2), (4, 1), (8, 1), (1, 1).
- **Launch rule:** before launch, I project the cost from Pilot 2's measured search rates (probes A and B, `learnpilots/probe_p2*`). I then run the **longest prefix of the priority list** that fits the remaining cap after A1, and after Part B if Part B runs on swart. Cells not run are reported as not run.

## 3. Part B: Programme C v0.3.2 checkpoints on miniF2F Valid

**Checkpoints and panel:**
- R-LN-21M and R-LN-42M, training seeds 1 and 2: 4 checkpoints, archived on Euler and Drive.
- miniF2F Valid (244). The post-pin slice adds NLL only.

**Protocol:** the frozen Programme C budget-8 protocol:
- search seed 41, B = 8, cached decoder K, cold verification;
- only the evaluation depth changes: r ∈ {1, 2, 4, 6, 8, 12}.

**Reference and parity:**
- The existing r = 3 wave-1 cells are the reference.
- The r-override code path must first reproduce one r = 3 cell **item for item** (R-LN-21M s1: 46 verified). Without that, Part B does not run.

**Loss diagnostic:** C1b-report or post-pin NLL by r with the D2 scorer, same r list. Cost: GPU minutes.

**Host:** the director decides:
- **Preferred:** Prover-Euler on Euler 2080 Tis. Estimate: the per-cell cost at r = 3 (≈ 10 min) × the relative generation cost (2 + 2r)/8 summed over the 6 depths ≈ 1.6 GPU-h per checkpoint, so ≈ 6.5 GPU-h for all four, under Euler's budget.
- **Otherwise:** swart after a relay. I build the Lean 4.24.0 / Mathlib `f897ebcf` Valid environment on CPU, and Part B counts against the 6 GPU-h above. In that case Part A's search prefix shrinks to fit.

## 4. Read-outs (stated before data; descriptive, no multiplicity correction)

**For each architecture and r:**
- verified solves, per seed and pooled;
- paired Δ against r = 3 by (theorem, seed), with exact two-sided McNemar p and a 95% CI;
- the anytime curve against Lean calls, which is matched by construction at 160 calls or 8 expansions;
- measured GPU-s per theorem and relative generation FLOPs (2 + 2r)/8;
- clock-cut share, cold-verification failure share, and failure classes where the harness records them.

**Labels:**
- **"Depth-elastic"** at an r > 3: pooled Δ > 0 with p < 0.05, and the NLL argmin at r > 3.
- **"Degrades"**: the mirror condition.
- **"Flat"**: otherwise.

**Compute view:** every Δ is shown next to the FLOP multiple it costs. C0's lesson applies: a depth gain only counts if it beats spending the same FLOPs on more expansions at r = 3. Follow-up A, at 32 expansions and r = 3, supplies that comparison on Valid for the same checkpoints.

**Use:** this feeds falsifier F1 in the opinion note and the January proposal. It does not by itself decide the hypothesis.

## 5. Order and records

1. A1 runs as soon as the GPU queue allows (short gpucoord ticket).
2. A2 runs after Pilot 1's search wave and after Pilot 2's training stages are in the queue. Pilot 2's searches keep priority.
3. Part B runs on the director's host decision.
4. Aggregates go to `reports/science_v2/programme_c/probe1_rsweep_report.md`. Per-item records stay private (swart /tmp; Euler).

## 6. Host decision (2026-12-30 03:36 CET, before any probe-1 data)

**Part B:** the director's decision (main `3dceed7d`) gives Part B to Prover-Euler on Euler 2080 Tis, capped at ≤ 8 GPU-h and ≤ 40 core-h. The r = 3 item-level parity gate runs first, on Valid only. Prover-Euler posts the aggregates in its STATUS, and Science writes the analysis. The analysis includes the FLOP-matched view against follow-up A's 32-expansion r = 3 results for the same checkpoints.

**Part A:** stays on swart under the full 6 GPU-h and 30 core-h. The A2 prefix rule (§2) therefore no longer reserves anything for Part B.
