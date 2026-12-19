# P2 protocol: verified expert iteration on Mathlib (baseline component)

Drafted 17 Dec 2026 18:35 CET. **Status: FROZEN 18 Dec 2026 03:51 CET** (round-1 dev done, round 2 launched; earlier revisions listed below were made before any EI dev result).
Original note: Frozen after the round-0 search on the train pool has been
smoke-tested and the fine-tune script exists, before any dev or test search with an EI policy.

**Positioning.** Expert iteration on prover-found, kernel-verified proofs is established (Polu & Sutskever 2020;
Polu et al. 2022; DeepSeek-Prover; AlphaProof). This is a **baseline component** of LVR-Prover v1, not a
contribution claim (reports/prover/positioning.md).

**Why it comes before P1.** The P1 headroom check (p1_protocol.md, 17 Dec 18:30) found that about 99% of
unsolved M4 v1 searches at k 8 end with an empty frontier. The binding constraint is candidate generation, which
EI trains directly. P1 ordering has at most ~1% headroom on the v1 policy.

## Question

Does fine-tuning the v1 policy on its own verified proofs of train-split theorems solve more held-out test
theorems at the same search budget than (a) the v1 policy and (b) a **step-matched control** fine-tuned for the same
number of steps on human data only? The atomic and +auto tracks are separate experiments and are never pooled.

## Data and split hygiene

- **Search pool:** 20,000 train-split theorems per track, random with seed 0, from `train_theorems.jsonl`
  (scripts/theorem_lists.py). It is the same pool in every round, so unsolved theorems are retried.
- **Dev:** 800 dev theorems (seed 0) from `dev_theorems.jsonl` (leakage-filtered). Used for every choice.
- **Test:** the 4,680 M4 test theorems. Locked; read once at the end.
- **Caveat:** the policies were trained on the pool theorems' human proofs. Found proofs are therefore biased to
  easy theorems and to alternatives of known proofs. This is the standard regime and is disclosed.

## Procedure (per track)

- **Round 0 policy:** tg_{atomic,auto}_v1 (seed 1, retrieval ret_v0 K 16).
- **Round r** (r = 1, 2):
  1. Search the pool with policy r−1 at the frozen M4 v1 settings: k 8, temp 1.0, 32 expansions, 120 s,
     10 s per tactic, tree dump on.
  2. Keep only proofs that pass file-level verification (`lake env lean`, no error, no sorry).
  3. Extract (goal state, tactic) pairs along each verified proof path from the tree dump. Retrieval premises are
     recomputed with ret_v0 as in training. If a theorem has several verified proofs across rounds, keep the
     shortest.
  4. Fine-tune from the round-0 weights (not from round r−1), 5,000 steps, bs 64, lr 1e-4 with 500 warmup steps
     and cosine decay. Each batch is a 50/50 mix of human train pairs and found-proof pairs (found pairs
     resampled).
- **Step-matched control C:** the same fine-tune (5,000 steps, same lr schedule, same seed) on human pairs only.
  It controls for the extra optimisation steps (symmetric-tuning rule).
- **Hyperparameters:**
  - The fine-tune lr is chosen once, by dev solved count after round 1, from {5e-5, 1e-4, 3e-4}.
  - The control C gets the same lr grid and its own dev-best lr.

## Measures

- **Dev, every round:**
  - solved and verified count;
  - candidate statistics from the search records (`stats`): applicable-tactic rate 1 − err/run, duplicate rate,
    mean expansions;
  - the share of unsolved searches with a non-empty frontier at budget end (this is P1's gate: P1 runs only if it
    reaches 10%).
- **Test (locked):** v1, C and EI-round-2 per track, with the same settings and search isolation (GPU alone).
  - Report verified solved counts with Wilson 95% CIs.
  - Paired McNemar for EI vs v1 and EI vs C.
- **Verdict:** "EI helps" on a track if EI-round-2 > C with McNemar p < 0.05 on test. Otherwise "not shown", with
  the effect size and CI. The headline is EI vs C, not EI vs v1.
- **Also reported:**
  - per round, the number of new verified proofs and the share that are one-liners;
  - whether found proofs differ from the human proof.

## Cost estimate

- Pool search: 20k theorems per track per round, 8 shards per track with both tracks concurrent (scripts/p2_round.sh), about 2–3 h per round (REPL file loading dominates). This is data generation, not a measurement, so it shares the GPU across tracks; dev and test searches keep search isolation.
  2 tracks × 2 rounds ≈ 8 h.
- Fine-tunes: 3 lrs × (EI + C) × 2 tracks, 5k steps each, ≈ 0.5 h each → about 6 h; they can share the GPU.
- Dev searches: about 1 h each. Test: 3 policies × 2 tracks × 4,680, about 18 h of exclusive GPU.
- Total about 1.5–2 days. Starts after Q2 seed 1 (B3tied_s1) finishes.

## Infrastructure status (17 Dec 18:35)

- `scripts/ei_extract.py`: verified proofs → (goal + ret_v0 premises, tactic) pairs. Smoke on 6 verified train
  proofs gives 8 pairs, 4 one-liners. Proof paths match the recorded proofs. REPL goal text has the same format as
  the trace goals the policy was trained on.
- `scripts/train_tacgen.py`: `init` (fine-tune from a run's weights, vocab checked), `extra` and `extra_frac`
  options. Without `extra` the RNG stream is unchanged.
- `scripts/m4_search.py`: per-theorem `stats` (candidates, Lean calls, errors, duplicate states, frontier left at
  budget end). Instrumentation only; search order and budget are unchanged.
- First candidate statistics (+auto, v1 policy, 46 train theorems): **7.6% of sampled tactics apply**
  (572 / 619 Lean calls error) and 8 give duplicate states. This is the number EI should move.

**Note (17 Dec 19:20).** The step-matched control C does not depend on EI data. Its 6 runs (2 tracks × lr
{5e-5, 1e-4, 3e-4}; `configs/p2_ctrl.jsonl`) therefore started at 19:21, while the round-1 pool search runs.
Fine-tunes share the GPU with the data-generation search. Dev and test searches keep isolation.

**Pre-freeze revision (18 Dec 00:25): data mix.** Round 1 will yield only ~70 atomic and ~450 +auto verified proofs.
A fixed 50/50 batch mix would repeat each found pair ~1,600× (atomic) over 5,000 steps and invite memorisation.
- The mix is set so that each found pair is seen about **20 times**: `extra_frac = min(0.5, 20·n_found_pairs /
  (5,000·64))`.
- Expected fraction: ~0.6% for atomic and ~4% for +auto.
- The control C is unchanged (human data only, same steps and lr grid), so EI − C isolates the found proofs.

## Round-1 pool search result (18 Dec 01:00; v1 policies, train pool)

| track | searched | solved | verified | applicable tactics | unsolved with non-empty frontier | pairs (verified, shortest per theorem) | one-liners |
|---|---|---|---|---|---|---|---|
| atomic | 17,692 | 67 | 66 (0.37%) | 10.8% | 211 (1.2%) | 178 | 13 / 66 |
| +auto | 17,692 | 389 | 362 (2.0%) | 9.9% | 101 (0.6%) | 687 | 193 / 362 |

- 2,308 of the 20,000 pool theorems were not searched: their declaration has no initial proof state in the file
  run (as in M4).
- The headroom result from P1 holds on train theorems too. Only 0.6–1.2% of unsolved searches stop with states left.
- Atomic proofs are mostly multi-step: 178 pairs from 66 theorems. +auto proofs are mostly one-liners
  (193 of 362).
- EI round-1 fine-tunes (`configs/p2_ei_r1.jsonl`, 20-epoch cap on found pairs) started 01:00 and run beside the
  control queue.

### Dev tie-break note (18 Dec 02:49, before any +auto dev result was seen)
- Atomic dev counts are tiny (1–3 solved of 710 searchable for the first 4 policies), so the atomic lr choice is mostly noise; it is reported as such.
- Tie-break for the lr choice (both EI and C): higher verified count, then higher applicable-tactic rate, then the lower lr.
- Summary script: scripts/p2_dev_summary.py.

## Round-1 dev results (18 Dec 2026 ~03:48 CET; 800 dev theorems, 710 searchable; GPU alone, 16 shards)

| policy | solved | verified | applicable % | frontier>0 of unsolved % |
|---|---|---|---|---|
| atomic v1 | 1 | 1 | 8.9 | 0.7 |
| atomic C lr 5e-5 / 1e-4 / 3e-4 | 3 / 3 / 3 | 3 / 3 / 3 | 9.1 / 9.7 / 9.1 | 0.4 / 0.8 / 0.6 |
| atomic EI-r1 lr 5e-5 / 1e-4 / 3e-4 | 2 / 2 / 2 | 2 / 2 / 2 | 9.9 / 9.5 / 10.5 | 1.3 / 0.6 / 1.0 |
| +auto v1 | 21 | 21 | 9.6 | 0.6 |
| +auto C lr 5e-5 / 1e-4 / 3e-4 | 13 / 16 / 18 | 13 / 15 / 17 | 8.7 / 9.9 / 9.0 | 0.3 / 0.6 / 0.1 |
| +auto EI-r1 lr 5e-5 / 1e-4 / 3e-4 | 20 / 20 / 18 | 20 / 20 / 18 | 10.6 / 9.9 / 10.9 | 1.0 / 0.3 / 0.6 |

**Choices (by dev verified count, tie-break rule of 02:49):**
- atomic: C lr 1e-4 (3-way tie, highest applicable rate); EI lr 3e-4 (3-way tie, highest applicable rate). Atomic counts are too small to separate anything; reported as noise.
- +auto: C lr 3e-4 (17); EI lr 5e-5 (tie with 1e-4 at 20, higher applicable rate).

**Readings (dev, not test; n = 710, differences of a few theorems are within noise):**
- No fine-tune beats v1 on dev (+auto v1 21). Human-only continuation (C) is at or below v1 (13–17); EI-r1 recovers to about v1 (18–20). EI vs C on +auto at the chosen lrs: 20 vs 17.
- The applicable-tactic rate barely moves (8.7–10.9%). One round of ~700 found pairs does not change candidate quality much.
- P1 gate: the non-empty-frontier share of unsolved searches is ≤ 1.3% for every policy, far below 10%. **P1 stays parked.**

**Round 2** launched 18 Dec 03:50 with p2EI1_atomic_lr0.0003 and p2EI1_auto_lr5e-05 on the same 20k pool, LOG_FAIL=true (failed tactics + Lean messages kept in the tree dump for track C; search behaviour unchanged). Fine-tune round 2 then uses the dev-chosen lrs above on cumulative pairs (rounds 1+2, shortest proof per theorem), from round-0 weights; the locked test compares v1, C (chosen lr) and EI-r2.

## Round-2 pool search result (18 Dec 2026 09:31 CET; EI-r1 policies, same train pool, failure logging on)

| track | searched | solved | verified | applicable | unsolved with non-empty frontier | new vs r1 / lost vs r1 | cumulative theorems → pairs (one-liners) |
|---|---|---|---|---|---|---|---|
| atomic | 17,692 | 89 | 88 (0.50%) | 10.3% | 182 (1.0%) | +26 / −4 | 92 → 223 (26) |
| +auto | 17,692 | 460 | 432 (2.44%) | 10.7% | 128 (0.7%) | +123 / −53 | 485 → 897 (258) |

- On the train pool, EI-r1 finds more proofs than v1 did (atomic 66 → 88, +auto 362 → 432). This is the in-distribution
  number: these policies were trained on round-1 proofs of the same pool, so it is not evidence of held-out gain
  (dev round 1 showed none).
- Frontier share stays ≤ 1%: P1 remains parked.
- EI-r2 fine-tunes (`configs/p2_ei_r2.jsonl`) started 09:31; then BFS pause and isolated dev r2 (scripts/p2_after_r2.sh).

## Round-2 dev results (18 Dec 2026, dev r2 done before the locked test started; same 710 searchable dev theorems)

| policy | solved | verified | applicable % | frontier>0 of unsolved % |
|---|---|---|---|---|
| atomic EI-r2 (lr 3e-4) | 2 | 2 | 10.6 | 1.6 |
| +auto EI-r2 (lr 5e-5) | 22 | 21 | 10.0 | 0.7 |

- Compare round 1 (same dev set): +auto v1 21, C 17, EI-r1 20; atomic v1 1, C 3, EI-r1 2.
- EI-r2 equals v1 on +auto dev (21 vs 21). Two rounds of verified EI at this scale give no held-out gain on dev.
- Locked test (scripts/p2_test_chain.sh → p2_test.sh, tag `final`) started automatically after dev r2: v1, C, EI-r2
  per track, one policy at a time, 16 shards, GPU alone. BFS-Prover miniF2F run paused, resumes after the test.

## LOCKED TEST RESULT (18 Dec 2026 13:55 CET; 4,680 M4 test theorems, frozen settings, GPU alone, 16 shards, one policy at a time)

| track | v1 | C (human-only, dev-best lr) | EI-r2 (dev-best lr) | EI-r2 vs C (only EI / only C, exact McNemar) | EI-r2 vs v1 |
|---|---|---|---|---|---|
| atomic | 21 (0.45%, CI 0.29–0.69) | 15 (0.32%, 0.19–0.53) | 15 (0.32%, 0.19–0.53) | 7 / 7, p = 1.00 | 7 / 13, p = 0.26 |
| +auto | 149 (3.18%, 2.72–3.73) | 149 (3.18%, 2.72–3.73) | **182 (3.89%, 3.37–4.48)** | **51 / 18, p = 0.0001** | 50 / 17, p = 0.0001 |

**Verdict (pre-registered rule):** +auto: **"EI helps"** (EI-r2 > C, p < 0.05; +33 theorems, +0.71 pp). Atomic:
**"not shown"** (EI-r2 = C = 15; both below v1 21, n.s.).

**Readings and caveats**
- Dev (710 theorems) did not show this (+auto EI-r2 21 vs C 17 vs v1 21). Dev was underpowered for a ~0.7 pp effect;
  the test is 6.6× larger. The verdict rests on the locked test as planned; dev was only used for lr choice.
- The step-matched control equals v1 exactly (149 vs 149, 31/31 discordant): extra human-data steps do nothing, so
  the gain is attributable to the found-proof data.
- **What EI learned:** first tactics of verified test proofs shift toward automation: `grind` 26 → 58,
  `simp` 48 → 60, `ext` 38 → 27. Of the 51 EI-only proofs, 21 are one-liners (10 bare `grind`) and 30 are multi-step.
  The found-pair data has the same tilt (`simp` 316, `grind` 148 of 897 pairs). EI mostly teaches the policy *when to
  call the checker's automation*.
- **Against the non-learned baseline:** portfolio + grind (M4, 16 Dec) solves 176. EI-r2 182 is +6 over it (not
  tested for significance; different harness run), and 28 of EI's 51 gains over C are theorems portfolio + grind
  also solves. EI-r2 adds more proofs outside the portfolio than C (34 vs 23); union EI-r2 ∪ portfolio+grind = 210
  (C ∪ portfolio+grind = 199).
- The applicable-tactic rate moves little (9.5% → 10.3%), and the frontier share stays < 1%: candidate generation
  is still the bottleneck. P1 stays parked.
- **Positioning:** verified EI is an established technique; this is a baseline-component result at 5M parameters
  and ~900 found pairs, not a contribution claim.

## Post-hoc caveat (18 Dec 2026 16:10 CET; does not change the verdict)
Track C found a harness artifact: the REPL's `allTactics` proof states lack the file's own earlier declarations (reports/prover/trackC_feasibility.md, "Harness artifact").

- All P2 arms use the same states and theorems, so the comparisons and McNemar tests are unaffected.
- Absolute solve rates are lower bounds.
- A re-run with fixed states would be a new experiment, not a revision of this locked test.

## Harness-v2 dev re-evaluation (post hoc; complete 2026-12-19 06:20 CET)
The six frozen P2 policies were re-searched on the same 710 dev theorems with prefix-environment states (harness v2),
GPU alone, M4 settings. This is a new experiment on dev, not a revision of the locked test.

| track | v1 | C | EI-r2 | EI-r2 vs C (only EI / only C, exact McNemar) | EI-r2 vs v1 |
|---|---|---|---|---|---|
| atomic | 19 | 20 | 19 | 5 / 6, p = 1.00 | 6 / 6, p = 1.00 |
| +auto | 81 | 88 | 92 | 24 / 20, p = 0.65 | 27 / 16, p = 0.13 |

- Fixing the states raises absolute counts about 4× (v1-harness dev: atomic 1–3, +auto 17–21). The ordering on +auto
  (EI ≥ C ≥ v1) matches the locked test, but the dev differences are not significant, as expected at this size.
- Atomic EI shows no gain under v2 either, consistent with the locked test verdict "not shown".
- The atomic EI-r2 run was delayed: its 18 Dec run crashed with the others (my m4_search edit, fixed 20:44), and ran under the shared GPU lock on 19 Dec
  (05:54–06:05, rc 0).
