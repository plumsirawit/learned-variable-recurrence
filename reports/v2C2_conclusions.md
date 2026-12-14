# v2-C2 conclusions: trace budget × verified self-training (complete 2026-12-14 12:37 CET; 36/36 runs)

Tables: `reports/v2C/results_c2.md` (`scripts/analyze_v2c2.py`). Preregistration: `reports/preregistration_v2C2.md`
(frozen 14 Dec 09:20). Test sets: the frozen v2-C sets, 1000 items per size, each evaluated once.

All arms use the LR step (local band, compaction tape, fixed-point halting) without random strings.
- **T-k** learns from k traced instances only.
- **T-k+ST** adds verified self-training: greedy rollouts on answer-only instances, and only those that halt
  on the correct final answer contribute their own (state, rewrite) pairs.

## Preregistered hypotheses

| hyp. | criterion | result | verdict |
|---|---|---|---|
| H4a | C-ADD k = 128: T+ST − T ≥ 10 pts at n = 16 | 89.4 − 44.0 = **+45.4** | **PASS** |
| H4b | largest k: T+ST ≥ T − 2 pts at 2× size | C-ADD 100.0 vs 99.9; p23 80.9 vs 77.4 | **PASS** (both tasks) |
| H4c | k\*(T+ST) ≤ k\*(T) (≥ 95% at 2× size in ≥ 2/3 seeds) | C-ADD 1024 vs 1024 | **PASS** (weakly: equal) |
| H4c | same, C-EXPR p23 | ∞ vs ∞ | **INCONCLUSIVE** (no k in the grid reaches 95% at d = 6) |
| H4d | (exploratory) ST improves struct more than redex on p23 | k = 1024: d3 +6.7 vs +12.1; d6 +24.4 vs +11.6 | **mixed** (see 4) |

## Findings

1. **The local loop needs far fewer traces than v2-C used.**

   On C-ADD, 1024 traced instances give 99.8–100% at every size up to n = 20. v2-C saw about 770k
   instances, so this is roughly 750× fewer traces.

   On C-EXPR mod 23, 8192 traces give exact arithmetic (per-redex 100%) and 99% at d = 3. Structural
   extrapolation stays limited, though: 77% at d = 6 and 52% at d = 8. With unlimited traces in v2-C the
   figures were 97 and 90 (LR-tree). The scarce resource on C-EXPR is coverage of structural windows, not
   arithmetic facts, which fits the v2-C coverage reading.

2. **Verified self-training substitutes for traces at intermediate budgets (H4a).**

   On C-ADD at k = 128, the number of fully correct trajectories rises from 44% to 89% at n = 16 (mean;
   seed 18 is exact at every size). This uses 128 traces plus 77k answer labels.

   On p23 at k = 1024, final EM roughly doubles at every depth (d3 33 → 60, d6 9 → 23). Halting improves
   (d8 66 → 94), and so do structure (d6 56 → 80) and arithmetic (77 → 90).

   Self-training is neutral to positive when traces already suffice (H4b). On p23 at k = 8192 it raises d8
   EM from 52 to 61, but halting falls slightly (96.4 → 92.6).

3. **Self-training cannot start from too little, and can reinforce unfaithful procedures.**

   At k = 16 on C-ADD, only 28% of rollouts verify, and EM stays below 17%. Many verified answers come from
   wrong intermediate states: at n = 8, EM is 16.7 but traj only 10.8, so about 35% of correct answers have
   a wrong trajectory. For comparison, at k = 128 EM and traj agree to within 0.1.

   The final-answer verifier thus admits shortcuts when the model is weak. Where it works, it works through
   the model's partially correct procedure.

   On p23 at k = 128, self-training slightly *lowers* structural accuracy (d3 43 → 35) while raising EM
   a little (4 → 8). There, self-training is fitting outcomes rather than steps.

4. **H4d is not supported as stated.**

   The prediction was that self-training helps structure more than arithmetic, because a verifier cannot
   supply table entries. At k = 1024, self-training improves per-redex arithmetic by about 12 points at
   every depth. It also improves structure, by more at depth (+24 at d = 6) and by less at d = 3 (+7).

   The model's verified rollouts evidently include arithmetic it computes correctly but was never shown in
   a trace. Self-training consolidates those entries. It cannot add entries the model never gets right:
   at k = 128, arithmetic only rises from 27 to 31%.

## Exploratory addendum to v2-C: mod 97 at 4× steps (48k; not preregistered)

| run | d = 3 | d = 4 | d = 6 | d = 8 | per-redex d = 3 |
|---|---|---|---|---|---|
| LR s17 | 97.6 | 95.0 | 89.9 | 87.8 | 99.5 |
| LR s18 | 100.0 | 100.0 | 99.9 | 99.7 | 100.0 |
| LR-tree s17 | 99.9 | 99.5 | 92.7 | 79.9 | 100.0 |
| LR-tree s18 | 99.5 | 98.1 | 90.0 | 72.1 | 100.0 |

The v2-C mod-97 failure (H3a FAIL at 12k steps) was a step-budget effect. At 48k steps every run learns
the 3 × 97² operation table (per-redex arithmetic ≥ 99.5%). LR with random strings then extrapolates
(s18 exact to d = 8), while LR-tree degrades structurally at depth, as on p23. The preregistered verdict is
unchanged, because it was defined at the frozen budget.

## Implications

- Trace-efficiency is a better framing than trace-free learning for this architecture. A small number of
  traces plus outcome-verified self-training gets close to full supervision on C-ADD. A cold start from
  answers alone was not attempted: about 1e-7 success per random rollout (prereg).
- Outcome verification needs an intermediate-state check, or enough traces, to avoid reinforcing shortcut
  trajectories. This matters for v2-D, where the verifier is a proof checker and intermediate steps are
  checkable by construction (each tactic step either type-checks or does not).
- Next: v2-D, goal-conditioned selection of primitives, starting with D1 (permutation reachability) and D2
  (equational rewriting). Expert iteration with an exact step-level verifier is the natural successor of
  T-k+ST.
