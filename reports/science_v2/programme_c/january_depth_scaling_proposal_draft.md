# January proposal (DRAFT): depth versus parameters at matched data and compute (probes 2–3)

**Draft, 30 December 2026 · Science (swart).** For the mid-January go/no-go. Responds to the director's note `2026-12-30_recurrence_scaling_ideas_for_science.md` (Plum's hypothesis) and to Science's opinion `reports/handoff/notes_from_science/2026-12-30_recurrence_scaling_opinion.md` (falsifiers F1–F4).

**Status:** not a preregistration, and it will not be frozen. Per the owner decision (`2026-12-30_january_recipe_authority_ribeiro.md`) it is an **input** to one superseding January preregistration. Science writes that after Ribeiro's ~200M recipe recommendation (due 31 Dec 23:59). Nothing here runs before Plum approves that prereg's budget and host. Every rate is a projection from swart L40S measurements, flagged where extrapolated. The design is finalised after Pilot 2 (H-D1), Probe 1 (F1) and the v0.5 freeze.

## 1. Question

At matched training tokens and matched inference FLOPs, does R-LN with trained depth turn extra loops into verified proofs at a better rate than adding dense parameters?

Plum's "R-LN-42M ≈ 1B" is the far end of this curve. It is reported as an extrapolation only if the curve supports it.

## 2. What decides which tier runs (December evidence)

| Pilot 2 H-D1 (21M, v0.3.2) | Probe 1 (untrained depth) | January plan |
|---|---|---|
| "helps" | any | **T2** (42M on v0.5), with T1's 21M arms folded in as the small end |
| "no detectable difference" | flat or elastic | **T1** first: does more data unmask depth? Then T2 only if T1's H-J1 passes |
| "no detectable difference" or "hurts" | degrades | **No T1/T2.** Write the 5M / 21M / 42M negative with mechanism (paper option b); consider T3 retrieval on the R-LN arm as a separate question |

## 3. Tiers

**Common to all tiers:**
- **Data:** v0.5 train split only, pinned at the 31 Dec freeze. Dev panel, miniF2F and PutnamBench are never training data.
- **Recipe:**
  - the Programme C architecture family;
  - for depth-trained arms, Pilot 2's recipe: input re-injection, truncated backprop K = 8, staged r̄, fresh AdamW per stage, constant lr after warm-up;
  - `mb_sort 4` for throughput.
- **Evaluation:**
  - the dev panel (710, prefix states, the 23 fixed fallbacks) on swart, and miniF2F Valid on Euler;
  - Test stays reserved for one confirmatory cell set after the January decision;
  - r-sweeps, an expansion-matched control (r = 3 at the FLOPs of the best r) and solves plotted against inference FLOPs.

### T1: does depth training survive more data? (21M, ≈ 25 GPU-h)

- **Arms:**
  - R-LN-21M base on a ¼-pass v0.5 subset (≈ 70k updates, r̄ 3), 2 seeds;
  - from each base, DC-inj (r̄ 6 → 12 → 24, 3 × 8k) against C3 (r̄ 3, 3 × 8k), as Pilot 2;
  - dense references D8-21M (width ≈ 448) and D8-42M on the same subset, 1 seed each.
- **Primary H-J1:** DC-inj at r̄_last against C3 at r = 3, verified solves on the dev panel, paired by (theorem, seed), exact McNemar, Pilot 2's rule.
- **Cost:**

  | item | GPU-h |
  |---|---:|
  | bases, 2 × 70k / 8.8 upd/s | 4.4 |
  | DC-inj and C3 tails (Pilot 2 rates) | 6.4 |
  | dense references, 70k / 16 and 70k / 8.8 | 3.4 |
  | searches, about 8 runs × 0.6 + deep-r overhead | ≈ 9 |
  | **total** | **≈ 23–25** |

  The ≈ 16 upd/s for D8-21M is extrapolated from 8.8 upd/s at 42M-equivalent compute. CPU is ≈ 60 core-h.

### T2: depth versus parameters at 42M (≈ 100–130 GPU-h)

- **Arms** (1 pass of v0.5, ≈ 282k updates at batch 64; 1 seed unless noted):
  - **Dense curve:** D8-21M, D8-42M, D8-84M, plus optionally D8-168M (width ≈ 1,280).
  - **R-LN-42M base** (r̄ 3) to 70% of the pass. Then two tails over the last 30%:
    - **DC-inj:** r̄ 6 then 12.
    - **C3:** r̄ 3.
  - **Key tails replicated:** 2 seeds for both tails, sharing one base per seed.
- **Primary H-J2:**
  - At the FLOPs of R-LN-42M at its best r, do verified solves exceed the dense curve's interpolated value?
  - The curve is solves against parameters, read at equal inference FLOPs per expansion.
  - Pre-specified as: R-LN-42M (best r, DC-inj) − D8-84M > 0 on the dev panel at matched expansions, and above the D8 curve on Valid.
  - The 1B extrapolation is reported only if the dense curve rises over 21M → 84M (it did not on v0.3.2).
- **Secondary:**
  - H-J3: DC-inj tail against C3 tail at 42M (Pilot 2's question at scale).
  - Compute-matched expansion control: r = 3 with more expansions at equal FLOPs.
  - F4 failure classes: recall against tactic errors.
- **Cost:** rates are extrapolated by parameter count from the 21M measurement. 42M-equivalent compute is 8.8 upd/s; 84M-equivalent ≈ 4.5; 168M ≈ 2.3.

  | item | GPU-h |
  |---|---:|
  | D8-21M / 42M / 84M | 4.9 + 8.9 + 17.4 |
  | R-LN-42M base to 70% (84M-equivalent compute) | 12.2 per seed |
  | DC-inj tail (30% at r̄ 6/12, ≈ 2.3× slower) | ≈ 12 per seed |
  | C3 tail (30% at r̄ 3) | 5.2 per seed |
  | 2 seeds of R-LN-42M | 2 × 29.4 = 58.8 |
  | searches and r-sweeps (dev panel on swart; Valid on Euler at ≈ 1.6 GPU-h per checkpoint) | ≈ 20 |
  | **total without D8-168M** | **≈ 110** |
  | D8-168M (optional) | + 34 |

  CPU is ≈ 250 core-h, dominated by searches.
- **Wall time:** on one L40S, ≈ 5 days without D8-168M. Splitting the dense curve to Euler 4090s halves it.

### T3: knowledge add-on (retrieval), optional

- Premise retrieval (the existing retriever track and premise infrastructure), added at inference to the best T2 arm and to D8-84M.
- Tests F4: if loops help tactics but not recall, retrieval should help the R-LN arm more.
- Cost: ≈ 10 GPU-h (retriever embedding plus searches). Its own preregistration.

## 4. Stop rules (all tiers)

- **Divergence:** as Pilot 2 §7 (dev-NLL guard, residual growth at r̄).
- **Futility after the bases:** if the R-LN base at 70% is more than 2 points below D8-42M on the dev panel at r = 3, the DC-inj tail still runs, but D8-168M is dropped.
- **Cost:** re-projection before each stage. Caps are per tier as approved, with no borrowing between tiers.

## 5. Open items before freezing

1. Pilot 2 outcome (H-D1, H-D3, stabiliser separation) and Probe 1 (Parts A and B).
2. v0.5 pin (31 Dec 18:00 package): split, effective pair count, contamination exclusions; the vocabulary must cover v0.5's characters.
3. **Host:**
   - swart L40S alone makes T2 a ≈ 5-day run;
   - Euler 4090s for the dense curve need the parity checks used in C1b;
   - Ribeiro's L40S is busy with autonomous EI until 31 Dec.
4. Whether the January plan's R-LN focus (`a38deab9`) prefers T2 at 42M or a 84M R-LN.
