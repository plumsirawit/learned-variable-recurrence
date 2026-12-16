# LVR-Prover v1, M4: held-out Mathlib theorems (running log of results)

**Setup** (see `reports/prover/stage3_data_plan.md`):
- Test theorems: file-level split, leakage-audited (5,242). Of these, 4,680 have a top-level `:= by` proof and
  are the evaluation set.
- Search harness: `scripts/m4_search.py`.
  - Proof states come from REPL file mode, in the right file context.
  - Every claimed proof is substituted into a fresh copy of the file and compiled with `lake env lean`. Any error
    or `sorry` rejects it. The check was tested on wrong, `sorry` and `admit` proofs.

## 15 Dec 09:45: automation-alone reference (no learning)

One-shot portfolio, each tactic tried once on the initial goal, in this order:
`rfl, simp, aesop, omega, linarith, norm_num, decide, ring, exact?, tauto, positivity, simp_all, trivial,
assumption, exact le_rfl`. 10 s timeout per tactic, 120 s per theorem.

| track | verified / evaluated | % |
|---|---|---|
| +automation (portfolio) | 148 / 4,680 | 3.2 |
| atomic-only (the atomic tactics in the portfolio: `rfl`, `trivial`, `assumption`, `exact le_rfl`) | 10 / 4,680 | 0.2 |

The first succeeding tactic was `aesop` 102 times, `simp` 26, `rfl` 10, `exact?` 7, `tauto`/`omega`/`simp_all` 1
each.

Two REPL-closed proofs, both `simp` in `Algebra/Group/Units/Basic`, failed the file-level check: the
substituted proof broke a later `calc` in the same file. They are counted as failures.

Mean wall time is 1.1 s per theorem.

## M4 v0 neural search protocol (frozen 15 Dec 09:39, before any neural search result)

- **Policies:** `tg_atomic_s1` (atomic track) and `tg_auto_s1` (+automation track). Both are char-level, 5.07M
  parameters, 30k steps at bs 64, lr 3e-4, warmup 1k.
- **Search, fixed with no tuning on test:**
  - best-first search;
  - per expansion, k = 8 tactics sampled at temperature 1.0 (row 0 greedy), deduplicated;
  - at most 32 expansions and 120 s per theorem;
  - 10 s per tactic.
- **Atomic track:** candidates whose head is not atomic-class are discarded before being run.
- **Evaluation set:** all 4,680 top-level test theorems; 12 shards per track (memory); same verification as above.
- **Reported:**
  - verified %, per track, alongside the automation-alone reference;
  - the union with the portfolio;
  - a breakdown by Mathlib area.
- **Untrained-prior baseline:** the same search with an untrained policy, on a 500-theorem subset (seed 0 file
  shuffle).

## 15 Dec 12:20: M4 v0 neural search results (frozen protocol above; all 4,680 top-level test theorems)

| method | verified | % | REPL-closed but rejected by file check |
|---|---|---|---|
| automation portfolio, one shot (reference) | 148 | 3.2 | 2 |
| **v0 +automation track** (tg_auto_s1, best-first) | **145** | 3.1 | 4 |
| union portfolio ∪ v0-auto | 187 | 4.0 | – |
| portfolio restricted to atomic tactics | 10 | 0.2 | – |
| **v0 atomic track** (tg_atomic_s1) | **22** | 0.5 | 2 |
| v0 atomic, strict (no automation token anywhere in the proof) | **21** | 0.45 | – |

**Findings**
1. **The +automation policy matches the portfolio in count (145 vs 148) with a different solved set.** 39
   theorems are solved only by the policy and 42 only by the portfolio, so the union is 187. Proof lengths: 88
   one-step, 42 two-step, 9 three-step, 6 four-step. The policy does produce multi-step proofs, e.g.
   `ext; simp`, `intro h'; simp at h h'; grind`.
2. **The atomic track is 2.2× the atomic one-shot reference** (22 vs 10; 21 strict). It includes multi-step
   structural proofs:
   - `cases m; ext i : 1; rw [ofFn]; cases h; rfl; ext i; cases h; rfl`
   - `ext a j; congr; ext n; rw [rename_eq]; congr; congr with n; simp_rw [comp_aeval_apply]`

   Absolute coverage is very low (0.5%).
3. **Search is bottlenecked by tactic validity, not budget.**
   - 4,519 of 4,680 searches (97%) ended because the queue emptied: every sampled tactic failed, or led to a
     repeated state. They did not hit the 32-expansion or 120 s limit.
   - Mean expansions per theorem were 2.1–2.7, and mean wall time 4.3–4.5 s.
   - The v0 char-level policy almost never produces a valid premise name for `rw`/`exact`/`apply`. It has no
     retrieval and no premise context.
4. **By area:** almost all successes are in `Data/` (87 of 440 on the +automation track), plus `Algebra/` 14.
   Nearly 0 in Analysis, Topology, RingTheory, MeasureTheory, CategoryTheory and Combinatorics.
5. **Atomic-track leak, found and reported.** The atomic filter checks only the tactic head. One atomic-track
   proof hides `grind` inside `exact fun _ ↦ by grind`. The strict count is reported above. Training data for
   the atomic track has the same head-only definition; v1 will filter nested automation in both training and
   search.

**Diagnosis → v1 plan.** Not yet run; it will get a new frozen protocol.
- **Premise access is the main gap.** Add premise retrieval: a dense retriever over Mathlib declaration names and
  types from the train split, with the retrieved premises put into the tactic generator's context. This is stage
  3 of the review plan.
- **More candidates per expansion while the queue is shallow**, e.g. k = 32. This is cheap, since searches end
  after ~4 s.
- **Strict atomic filtering** in both training data and search.

**Untrained-prior baseline (protocol item).** Same search with a randomly initialised policy, on the first 30 test
files of the seed-0 shuffle. The protocol said 500 theorems; these files contain 316 test theorems, of which 294
are top-level. Result: **0/294** on both tracks.

## 15 Dec 18:40: M4 v1 results, primary k = 8 (protocol `m4_v1_protocol.md`; all 4,680 top-level test theorems)

| arm | verified | strict atomic | search ended with empty queue | REPL-closed but rejected by file check |
|---|---|---|---|---|
| v0 atomic (head-only filter) | 22 | 21 | 98.1% | 2 |
| **v1 atomic + retrieved premises** (strict) | **18** | 18 | 98.5% | 1 |
| **v1 atomic, no premises** (strict) | **17** | 17 | 98.3% | 0 |
| v0 +automation | 145 | – | 96.6% | 4 |
| **v1 +automation + retrieved premises** | **143** | – | 96.3% | 7 |

**Findings**

1. **Retrieved premises in context do not improve search.**
   - Atomic: 18 with premises vs 17 without, and 21 for strict v0.
   - +automation: 143 vs 145 for v0.
   - The differences are within noise, and the solved sets differ: only 6 overlap between the two v1 atomic arms;
     the union of all atomic arms is 37.
2. **The search bottleneck is unchanged.**
   - 96–98.5% of searches still end with an empty queue after ~2–3 expansions.
   - Retrieved premises did not make sampled tactics valid more often.
3. **Premise names do appear in solved proofs, about equally with and without retrieval**, so the gain from
   premises is not being realised. This counts verified proofs that name at least one Mathlib constant
   (approximate):

   | arm | proofs naming a Mathlib constant |
   |---|---|
   | v1 atomic, premises | 10 / 18 |
   | v1 atomic, no premises | 11 / 17 |
   | v1 +automation | 48 / 143 |
   | v0 +automation | 47 / 145 |
4. **Union with automation:** v1-auto ∪ portfolio = 181; v0-auto ∪ v1-auto ∪ portfolio = 205 (4.4%).
5. **Mishap disclosed.** The no-premise control (`tg_atomic_v1np`) was killed at 13:44 when its tmux window was
   replaced, and was restarted from scratch at 14:32 with the identical spec. Its result is unaffected.

**Prioritisation rule (`plan_review3.md`, fixed before these numbers): fires "premises ≤ no-premises" → order
Q3 → Q2 → Q1.** The next diagnostic, oracle premises (Q3a), separates "retrieval is poor" (dev R@10 is only 19%)
from "the char-level generator cannot use names it is given".
- A 64-record smoke test suggests the latter: oracle premises halve the premise-char NLL (0.57 → 0.30), but
  greedy decoding copies a gold name in only 1.6% of records.
- The full run (2,000 records) is queued after the k = 32 and miniF2F searches. It was started earlier, then
  stopped by me because GPU memory reached 45/46 GB next to the frozen k = 32 searches.

k = 32 (secondary) and miniF2F neural searches are running.

## 16 Dec 08:40: M4 v1 secondary result, k = 32 (same protocol, all 4,680)

| arm | k = 8 verified | **k = 32 verified** | k = 32: queue exhausted / 120 s timeout |
|---|---|---|---|
| v1 atomic + premises | 18 | **29** | 68.1% / 31.1% |
| v1 atomic, no premises | 17 | **40** | 78.9% / 20.3% |
| v1 +automation + premises | 143 | **169** | 65.6% / 30.8% |

1. **Wider sampling helps a lot.** +11, +23 and +26 theorems. The k = 8 searches were starved for valid
   candidates.
2. **Premises still do not help; at k = 32 they hurt the atomic track (29 vs 40).** This is consistent with the
   Q3a smoke test: the char-level model does not use names it is given.
3. **At k = 32 the 120 s budget starts to bind** (20–31% timeouts). The k = 32 runs shared the GPU overnight
   with other jobs (disclosed in plan_review3.md). Absolute k = 32 numbers are therefore a lower bound under
   contention.
4. **Union of every Mathlib method so far** (portfolio, v0, v1 at k = 8 and k = 32): **236 / 4,680 (5.0%).**

## 16 Dec 09:15: additional baseline, portfolio + `grind` (disclosed extra; the frozen portfolio is unchanged)

`grind` is a Lean core automation tactic. It was missing from the frozen one-shot portfolio, and the miniF2F neural
results showed that it matters. It is now run as an extra baseline under the same search harness.

| Mathlib test (4,680) | verified |
|---|---|
| frozen portfolio | 148 |
| **portfolio + grind** | **176** (+28, all solved by `grind`) |
| best neural, v1 +auto k = 32 | 169 |
| neural-only proofs not found by portfolio + grind | 62 |
| union of all methods | 238 (5.1%) |

Against the stronger baseline, the best neural search (169) is **slightly below** portfolio + grind (176). The
methods are complementary: 62 neural-only proofs.

## Contention audit (16 Dec 16:30)

All GPU processes during the M4/Q3 searches were our own (21 on the L40S at the time of the audit; CPU load ~22/128).
Training runs (Q1, Q2, policies) use step budgets, so their accuracy/solve metrics do not depend on contention; only timing fields (`ms_per_item`, `train_s`) do.
Searches use a 32-expansion budget *and* a 120 s wall clock per theorem, so contention can only hurt through the clock.
Each result record stores `exp` and `s`, which splits unsolved theorems into: clock-cut (exp < 32, s >= 115), budget-used (exp = 32) and no-moves-left (every candidate failed in Lean before the budget ran out).

| run | verified | clock-cut | budget-used | no-moves-left |
|---|---|---|---|---|
| v1_atomic_k8 | 18 | 0.6% | 0.6% | 98.4% |
| v1np_atomic_k8 | 17 | 0.0% | 1.3% | 98.3% |
| v1_auto_k8 | 143 | 0.3% | 0.2% | 96.2% |
| q3_oracle_tg_atomic_v1 | 21 | 0.3% | 0.7% | 98.5% |
| q3_ptr_auto | 137 | 1.1% | 0.2% | 95.7% |
| q3_ptr_atomic (partial, 602) | 1 | 1.7% | 1.0% | 97.2% |
| q3_oracle_ptr_atomic (partial, 546) | 1 | 2.6% | 1.3% | 96.0% |
| v1_atomic_k32 | 29 | 31.6% | 0.1% | 67.6% |
| v1np_atomic_k32 | 40 | 20.5% | 0.0% | 78.7% |
| v1_auto_k32 | 169 | 31.3% | 0.0% | 65.0% |
| portfolio (+grind) | 148 (176) | 0.0% | 0.0% | ~96% |

Conclusion: the primary k=8 results and the Q3 comparisons are essentially unaffected; their failures are the policy running out of valid tactics, not the clock.
At the solve rates involved, the clock-cut theorems could account for at most ~1-2 proofs per run, which does not change any Q3 conclusion.
The k=32 secondary results are clock-limited (20-32% clock-cut) and must be read as lower bounds under load; a quiet-GPU rerun of their clock-cut subset would be needed for an exact k=32 number.

**Planned quiet-GPU check (fixed before it runs, 16 Dec 17:40).** For each k=32 run, a random sample (seed 0) of 200 of its clock-cut theorems (1,477 / 958 / 1,465 for v1_atomic / v1np_atomic / v1_auto) is rerun with the identical search spec (k 32, temp 1.0, 32 expansions, 120 s, 10 s tactic timeout).
These runs have the GPU to themselves: the training jobs and their queue runners are paused with SIGSTOP, which is safe because training uses step budgets.
The estimate is corrected k=32 = reported verified + (sample verified / 200) × clock-cut count, with a binomial interval.
The search script gained an optional `only` subset filter for this; all other code is unchanged.

**Quiet-GPU check result (16 Dec 19:34–21:11).** The GPU ran only these 12 search processes, with training paused.

| run | reported | sample verified (of 200 clock-cut) | clock-cut in the original run | corrected estimate (95% CI) |
|---|---|---|---|---|
| v1_atomic_k32 | 29 | 0 | 1,477 | 29 (29–56) |
| v1np_atomic_k32 | 40 | 0 | 958 | 40 (40–58) |
| v1_auto_k32 | 169 | 4 | 1,465 | ~198 (177–243) |

- **Atomic k=32:** unchanged. No sampled clock-cut theorem was solved with a quiet GPU.
- **+auto k=32:** likely understated by about 30 proofs; the 4 sampled proofs are `grind`/`simp`/`rw` scripts. The interval is wide.
  - The rerun also draws new samples (temperature 1.0), so part of the gain may be resampling rather than speed. The correction is therefore an upper bound on the contention effect.
  - If it holds, +auto k=32 (~198) would exceed portfolio + grind (176). This is not claimed until a full quiet rerun.
- **Contention is not the main reason k=32 hits the clock.** Quiet, the cost per expansion fell from ~25–28 s to ~13–15 s (from 12.9 s to 5.9 s for np). Still, 56–60% of the sampled theorems were cut by the clock again. At k=32, the 120 s budget is binding by design.
- k=8, the primary protocol, is unaffected, as established in the audit.
