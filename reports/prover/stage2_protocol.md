# LVR-Prover v1, stage 2 protocol: verified expert iteration with a difficulty curriculum (AC monoid, atomic track)

Frozen 2026-12-14 22:05 CET, before the runs.
- Runner: `scripts/train_prover_ac2.py` (superset of the frozen stage-1 runner).
- Grids: `configs/prover_stage2A.jsonl` and `configs/prover_stage2B.jsonl`.
- Pilot: `s2p_*`, seed 1, 4k steps, pilot generator, dev only. All three variants were still weak at 4k steps; the GR
  encoder needs more than 10k steps even with full labels.
- Pilot fix: the replay-buffer cap was 5.7k per term size by mistake and is now 40k per term size.

## Expert-iteration (EI) mechanics

Every 50 steps the current policy attempts 256 fresh goals.
- **Goals:** each one is a random target tree scrambled by k random legal moves. 70% come from the current
  curriculum level (n atoms, k scramble moves), 30% from earlier levels.
- **Attempts:** 4 rollouts per goal (1 greedy, 3 sampled at temperature 1.0), with at most 2k + 4 steps.
- **Verification:** the shortest found proof is replayed in the Lean REPL. Only Lean-accepted proofs enter the
  replay buffer as (state, action) pairs.
- **Training mix:** half of each training batch comes from the buffer.
- **Curriculum:** levels run (n, k) for n = 4..10 and k = 2..min(16, 2n). The model moves up a level when ≥ 80% of
  at least 32 current-level goals are proved.
- **No hidden labels:** EI never uses BFS labels. Its only supervision is Lean-verified self-found proofs.

## Arms (seeds 17, 18, 19)

**A. Main question: extension beyond supervised data.** Each run starts from the seed's own stage-1 GR model
(`s1_GR_s<seed>/weights.pt`) and trains 15k more steps at lr 3e-4 (cosine schedule).

| arm | the half of each batch not taken from the EI buffer |
|---|---|
| A-EI | exact BFS labels on n 4..6, d ≤ 6 (as in stage 1); EI curriculum starts at level (6, 2) and can climb to n = 10 |
| A-SUP | (no EI) every batch is exact BFS labels on n 4..6, d ≤ 6; same steps (compute-matched control) |

**B. Secondary question: bootstrapping from scratch** (GR, 20k steps, lr 1e-3).

| arm | demonstrations | EI |
|---|---|---|
| B-EI0 | none | yes, from level (4, 2) |
| B-EI64 | 64 goals with full optimal traces | yes |
| B-SUP64 | same 64 goals | no |

## Evaluation

Same as stage 1:
- Test cells: n = 6 at d = 2..10; n = 7 and 8 at d = 4, 6; n = 10 at d = 4. 500 goals per cell.
- Metrics: greedy `solve`/`opt`, `beam4_opt`, and Lean replay of claimed greedy proofs.
- `proofs.jsonl` is additionally checked independently with `scripts/verify_proofs.py`.
- Budget-matched neural best-first search (`scripts/eval_ac_search.py`) against the BFS and heuristic GBF
  baselines (`scripts/baseline_ac_search.py`).

## Questions and expectations (descriptive, reported per seed)

- **Q1 (A).** Does A-EI beat A-SUP on cells outside the supervised range: greedy `solve` at n ∈ {7, 8, 10} and at
  n6 d ∈ {8, 10}? Expectation: yes, if the starting model is competent. A seed that failed stage 1 may not
  bootstrap at all.
- **Q2 (A).** Does EI cost in-distribution accuracy (n6 d ≤ 6)?
- **Q3 (B).** Does B-EI0 bootstrap, i.e. reach ≥ 50% greedy `solve` at n6 d4 in any seed? Is B-EI64 better than
  B-SUP64? D2b precedent: bootstrapping in 1 of 3 seeds.
- **Q4.** Lean rejects of rollouts: any nonzero count is a simulator-Lean mismatch and is reported as a bug.

## Amendment, 15 Dec 01:58: Lean REPL memory leak; EI runs restarted

The Lean REPL keeps every environment and proof state it creates. In each EI run its RSS grew to 25–28 GB after
about 3 h. That is about 157 GB across the runs, and machine-available memory fell to 89 GB. EI refreshes slowed
down sharply: some runs logged nothing for 1.5 h.
- All runs whose REPL or queue was affected were stopped: every EI run, plus s2A_SUP_s19 and s2B_SUP64_s19,
  whose queue windows were closed with them.
- `lvr/lean_repl.py` now restarts the REPL after 20k requests, only between proofs.
- The stopped runs were relaunched from scratch with identical specs.
- Completed runs (s2A_SUP_s17/s18, s2B_SUP64_s17/s18) do not use Lean during training. They are unaffected and
  are kept.
- Partial logs of the killed runs (up to 15k steps) are discarded: their log.jsonl is overwritten.

The dev numbers seen before the restart are quoted in STATUS and email only as interim observations. Notably,
B-EI64 vs B-SUP64 at 10k steps on n6 d4: 23/40 vs 2/8.
- Follow-up (02:30): the first version of the restart killed only the `lake` wrapper, which orphaned the `repl`
  child (~4 GB per restart). The bridge now starts the REPL in its own process group and kills the whole group.
  For the runs started at 01:58, which still use the old bridge, a reaper (`lvr-jobs:reaper`) kills my own
  orphaned REPL processes (owner = me, parent = init) every 60 s. Training is unaffected.
