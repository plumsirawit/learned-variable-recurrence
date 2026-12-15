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
