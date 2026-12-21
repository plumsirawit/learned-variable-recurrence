# Denoising-curriculum pilot: results and recommendation (2026-12-21 18:58 CET)

**References:**
- Preregistration: denoising_pilot_prereg.md (frozen in b0906c9; amendment 1 in e46e13d, before any scored run).
- C0 closure: 4604a39.
- Results: denoising_pilot_results.json (frozen analysis) and denoising_pilot_decoy_diag.json (diagnostic).
- Code: scripts/dn_pilot.py, scripts/dn_chain.sh, scripts/dn_decoy_diag.py.

**Data and scope:** C-ADD synthetic, dev only. No test sets, Lean, Mathlib, miniF2F or reserves.

**Cost: 0.56 GPU-h of 6** (one ticket, 18:21–18:55, 12 runs plus evaluation; profile 0.003). **0.64 CPU core-h of
48.** No runs failed or were retried.

## Preregistered verdict: **mixed or negative**, specifically a **ceiling effect**

On the pinned panels every arm reaches **100% exact match from update 2 onward at every size**, up to 20 digits
(2.5× the training length), in all 3 seeds:

| arm | n = 16 EM at updates 1 / 2 / 4 / 8 / 16 (mean of seeds 17–19) |
|---|---|
| A (pure noise) | 96.4 / 100 / 100 / 100 / 100 |
| B (shuffled levels) | 96.2 / 100 / 100 / 100 / 100 |
| C (ordered, memory reset) | 96.4 / 100 / 100 / 100 / 100 |
| D (ordered curriculum) | 96.4 / 100 / 100 / 100 / 100 |

- **Primary statistic:** D's gain from 4 to 8 updates at n = 16 is **0.0** on every seed.
- **Contrasts at 8 updates:** D − A, D − B and D − C are all **0.0**.
- **Thresholds:** missed (≥ 5 pts gain and ≥ 3 pts per contrast).
- **Other checks:** the leakage check is bit-identical in all 12 runs. Initially correct answers lost from 4 to 8: 0.
- **Compute control:** 4 independent 4-update runs with plurality voting: 100% in every arm.
- **Perturbation** (one candidate slot corrupted after update 4): by update 8, recovery is 100% in A, B and D and
  97.9% in C (memory reset).
- **Training:** loss converged to about 1e-3 in every arm; 2.10M parameters; about 660 s per run.

The ceiling makes the preregistered comparison **uninformative about the curriculum**: there is no headroom for D
to beat anything.

## Why the ceiling: a shortcut in the panels (diagnosed, not rescued)

**Design intent:** with J = 2, information moves 2 slots per update. Items with a carry chain L ≥ 9 should
therefore need more than 4 updates. Yet the L ≥ 9 bin was already **100% at update 1**.

**Cause:** in the v2-C generator (and so in the training draws and panels), every long run of digit pairs summing to
9 comes from chain forcing, which always places a carry generator just below the run. So "long 9-run ⇒ carry in" is
always right, and the model can answer locally without propagating anything.

**Diagnostic** (exploratory; existing checkpoints, CPU, blind inference; fixed seed 2026122199; 300 items per set;
n = 16):
- **Decoy items:** a 9-run of length k preceded by a non-generating pair (sum ≤ 8), so the correct digits in the run
  are 9s.
- **Positive items:** the same run preceded by a generator.

| set | EM at updates 1 / 2 / 4 / 8 / 16 (identical in A, B, C, D s17 and D s18–19 within 2 pts) |
|---|---|
| decoy k = 3 | 0 / 89 / 100 / 100 / 100 |
| decoy k = 6 | 0 / 0 / 96–98 / 100 / 100 |
| decoy k = 10 | **0 / 0 / 0 / 100 / 100** |
| positive k = 3, 6, 10 | 94–99 / 100 / 100 / 100 / 100 |

1. **Default guess:** the network's default guess is the shortcut ("carry"). It is **revised exactly when
   information from the deciding pair arrives** (about ⌈k/2⌉ + 1 updates at 2 slots per update).
2. **Depth extrapolation works, in every arm.** Decoys with k = 10 need more reach than the 4 trained updates give.
   They go **0% → 100% from 4 to 8 updates**, and stay at 100% at 16.
   - The recurrence is stable well beyond its training horizon.
   - This happens without the denoising curriculum (arm A) and without persistent memory (arm C).
3. **No advantage from the curriculum or from memory.** All arms behave identically on the decoys. Under the
   preregistered rule ("if all arms improve equally, attribute no extra depth benefit to the curriculum") that is a
   **negative for the curriculum.**

## Mechanistic reading, and the contrast with C0

**Why depth works here:** the state passed between updates is **bounded and near-discrete**. The candidate is fed
back as softmax probabilities over 10 digits, and memory has its own LayerNorm. The transition is **local** (Conv1d,
no positions). That is the regime where v2-C's discrete local rewrite (LR) extrapolated exactly. Here a learned
continuous transition with a bounded candidate behaves the same way, even with only answer supervision (no trace).

**Why depth fails in C0's R:** its iterate is an **unbounded residual stream**. The norm grows linearly and the step
size levels off at about 7% per iteration in a persistent direction (r_depth_diagnostics.md). The coda then sees
out-of-range states, which is the same failure as v2-C's I-cont.

**The likely ingredient for depth extrapolation** in these experiments is **a bounded or near-discrete recurrent
interface with local updates**, not a denoising curriculum. This is inferred from the contrast between two
experiments that differ in more than one factor (task, scale, supervision), so it is a hypothesis.

## Recommendation (honest assessment)

- **Archive** the denoising curriculum as a fix for C0's negative depth elasticity, as configured here:
  - In this pilot the plain recurrent baseline (A) already iterates stably and extrapolates in depth, so there is
    nothing for the curriculum to fix.
  - This does **not** refute the paper's long-rollout recipe (K = 20–160, re-noised prediction feedback, Sudoku and
    mazes). It was preregistered as not tested (prereg §5).
- **Benchmark lesson (recorded for any future C-ADD use):** chain forcing makes long carry chains locally
  predictable. Any depth or length test on C-ADD must include **decoy runs** (9-runs without a generator) in both
  training and evaluation. Otherwise it measures a shortcut.
- **The one decisive experiment, if a follow-up is wanted** (a proposal only; not run, needs owner review). Test the
  ingredient directly, on decoy-corrected C-ADD:
  - **Interface:** the same local transition with (i) the bounded softmax candidate, as here, vs (ii) an
    **unbounded continuous candidate**: raw logits or a residual state fed back, as in C0's R and v2-C's I-cont.
  - **Curriculum:** each with and without the ordered curriculum (A vs D).
  - **Prediction:** (ii) without the curriculum drifts and fails to extrapolate. The curriculum would earn a place
    only if it rescues (ii).
  - **Cost:** 4 arms × 3 seeds at the same recipe, about 0.6 GPU-h; it fits the remaining pilot cap (about 5.4
    GPU-h).
  - **Decision value:** it decides whether Track D's looped bodies need a bounded interface (an architectural
    constraint) or a training curriculum. That is the actual open question after C0.

  Per the proposal's stop rule ("stop after reporting; no rescue sweeps"), I have not run it.
