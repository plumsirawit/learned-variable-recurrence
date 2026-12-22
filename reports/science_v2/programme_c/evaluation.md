# Programme C evaluation: semantics, 8 → 16 → 32 extension, and cost (22 Dec 2026)

> **22 December owner amendment · [Programme C evaluation v2](../../handoff/notes_from_director/2026-12-22_programme_c_evaluation.md).** Historical Mathlib reservations and the fixed 710-problem endpoint below are superseded for Programme C. Recount the full eligible snapshot and assess a chronological panel before freeze. Keep miniF2F and PutnamBench quarantined.

## 1. Search semantics (retained, as corrected)

Seeded S3 best-first search (`scripts/m4_search.py` at the pinned commit). Settings:
- **Policy:** k = 8 samples per expansion at temperature 1.0, deduplicated. Candidates containing `sorry`, `admit`
  or `native_decide` are rejected.
- **Priority:** cumulative log-probability. With reexpand 2.0, an expanded node is pushed back with cost + 2.0, so
  the frontier never empties early.
- **Harness v2:** prefix-environment proof states (`states: prefix`), restart guard, replay of the tactic path after
  a REPL restart, tactic timeout 10 s.
- **Seeding:** `sample_seed` seeds torch, per theorem, from crc32(sample_seed | file | decl) before the search. With
  the same seed, root candidates were identical on 652/652 theorems; with different seeds, they differed on 652/652
  (B2 P0.1).
- **Budget:** `max_exp` expansions, with a non-binding clock (`max_s` 600). At 32 expansions, D4-5M had 0/710 clock
  cuts with a mean of 115 s (B2 P0).
- **Verification:** a full-file `lake env lean` of the theorem with the found proof spliced in. Only verified proofs
  count.
- **Symbolic control:** the same harness, policy-free, with portfolio + `grind` at the root. It solves 80/710.

## 2. Exact prefix property, which makes resumption unnecessary

**Claim.** For a fixed theorem, checkpoint, sample seed and hardware, the run at budget B is identical to the first B
expansions of the run at a larger budget B′, provided the clock is not binding. Identical means the same candidates,
the same Lean calls in the same order, the same tree and the same result if solved by B.

**Why it holds.** The loop condition is the only place the budget enters (`while pq and exp < max_exp and clock`).
Everything else is a deterministic function of:
- the RNG stream, which is consumed only by sampling, in expansion order;
- Lean's responses;
- the heap.

Nothing looks ahead at the remaining budget.

**Ways it can break, each logged:**
1. a binding clock;
2. a nondeterministic Lean response: a tactic near its 10 s timeout, or a REPL restart with a replay failure;
3. GPU nondeterminism across different hardware or kernels (objections O9).

**Empirical test** (CPU, D4-5M, 40 train theorems, sample seed 41, budgets 8, 16 and 32; `scripts/pc_prefix_test.sh`
and `scripts/pc_prefix_check.py`; 39 theorems completed at every budget; 39.3 CPU core-h, 5.3 h wall;
`prefix_check.json`):

| comparison | theorems | event prefix identical | outcome identical |
|---|---:|---:|---:|
| 8 → 16 | 39 | 39 | 39 |
| 8 → 32 | 39 | 39 | 39 |
| 16 → 32 | 39 | **38** | **38** |

- **The one mismatch** is an unsolved theorem in both runs. Its event sequences agree for the first 121 events.
  At event 122 the same tactic on the same goal returned `Unknown proof state` after 0.0 s in the 16-expansion
  run, but a new node in the 32-expansion run.
- **Cause:** a REPL-side state-handle loss (the restart-guard or replay path), not policy sampling and not a
  wall-clock tactic timeout.
- **Policy determinism holds exactly.** The prefix property is exact modulo Lean REPL faults: 116/117 comparisons,
  1 REPL-attributable divergence.
- **Consequences for the protocol:**
  1. Count and report `Unknown proof state` events per run, as a harness-fault rate.
  2. A proof found at budget B in a larger run is still a valid, kernel-verified proof (full-file verification),
     so anytime counts remain sound. They can differ from a separate run at budget B only through such faults.
  3. Run the primary endpoint (8 expansions) as its own run, or report the fault rate next to anytime counts
     derived from a larger run.
  4. zahedi: a REPL fix (re-replaying the path on `Unknown proof state` instead of recording a failure) would
     remove this source of divergence. It is worth checking before freeze.

**Consequences:**
- **Anytime counts at 1, 2, 4, 8 (16, 32) come from one run at the largest budget,** using the expansion at which
  each proof was found (`exp`). B2's D4 runs at 32 give these counts:

| run | 1 | 2 | 4 | 8 | 16 | 32 |
|---|---:|---:|---:|---:|---:|---:|
| D4 seed 1, sample seed 11 | 34 | 49 | 70 | 93 | 109 | 131 |
| D4 seed 2, sample seed 11 | 34 | 51 | 77 | 97 | 109 | 131 |

- **Extending 8 → 16 → 32 later needs no saved state.** Re-run only the theorems unsolved at the old budget, from
  scratch, at the new budget, with the same seed. By the prefix property this equals uninterrupted execution;
  theorems solved by 8 keep their result. The cost is the full new-budget search on the unsolved theorems (about 87%
  of the panel at 8), which re-spends the first 8 expansions on them.
- **True resumption (not recommended).** Exact checkpoint/restore is feasible but costly:
  - **To save:** the heap entries (cost, node id, goal, tactic path), the `seen` set, the node counter, statistics,
    and the torch CPU and CUDA RNG states after the last expansion.
  - **To restore:** REPL proof states cannot be serialized, because they are process-local handles. They are rebuilt
    by replaying each frontier node's tactic path (the existing `replay` used after restarts). That costs about
    frontier size × depth Lean calls, roughly 10–30 calls per theorem at 8 expansions, against about 58 calls for
    the expansions it saves.
  - **Equivalence** then also depends on replayed goals being pretty-printed identically, which we have not
    verified.
  - **Engineering:** about 1 day plus a validation run.
  - **Saving:** about 27% of a budget-16 search, or 52% of a budget-32 search, on unsolved theorems.
  - **Recommendation:** do not build it. Run at the largest affordable budget once, or re-run unsolved theorems.

## 3. Cost

**Measured at 5M** (B2 P0, D4, 32 shards sharing one L40S with a second evaluation):
- per expansion: 7.1 Lean calls, 4.2 s wall per shard;
- **Lean is only 3% of search wall time.** The other 97% is policy sampling: k = 8 sequences of up to 160
  characters, decoded without a KV cache, recomputing the full prefix at every step.

**Mean expansions per theorem** at budgets 8, 16 and 32 are 7.3, 14.2 and 27.4. Relative to budget 32, budget 8 costs
**0.27** and budget 16 costs **0.52**.

**Observed GPU cost per 710-theorem evaluation at budget 32, 5M:**
- about 1.1 GPU-h wall when 2 evaluations share the card, so about 0.55 card-hours each;
- the CPU side (32 REPLs) is not the bottleneck.

**Projection to 42M without a KV cache** (decode-bound; forward FLOPs per token grow 7.2× for D4-42M and 14.3× for
R-LN-42M or D8-84M against D4-5M):
- At 5M, decoding was latency-bound, so wall time grows less than FLOPs. A plausible range is 2–6× the 5M wall for
  4-block arms, and 3–10× for 8-application arms.
- Per evaluation at budget 8: **about 0.3–1.5 card-hours** (0.27 × 0.55 × 2–10).
- At budget 32: about 1.1–5.5 card-hours.
- **This must be calibrated** (zahedi). A per-application KV cache could cut decode cost several-fold. It requires
  logit-equivalence tests against the reference, as zahedi proposed.

**Design options** (12 checkpoints = 6 arms × 2 training seeds), in GPU-h for searches at the midpoint of the
projected range:

| Option | Searches | Relative units (budget-32 run = 1) | GPU-h (midpoint) | Power (H1 non-inferiority, true 0, panel) |
|---|---|---:|---:|---|
| zahedi: 2 seeds × budget 8 | 24 | 6.5 | about 15 | 0.66 |
| **recommended: 4 seeds × budget 8** | 48 | 13 | about 30 | 0.80 |
| 4 seeds, of which 2 at budget 32 (gives 8 for four seeds, 32 for two) | 48 | 30.5 | about 70 | 0.80 at budget 8 |
| 2 seeds × budget 32 | 24 | 24 | about 55 | 0.55 at budget 32 (C0 clock-inflated) |

**Recommendation:**
- Primary: 4 search seeds × budget 8, from runs at budget 8.
- If calibration shows R-LN-42M decode at the low end, run two of the four seeds at budget 32. The 16 and 32 anytime
  curves then come for free, as exact prefixes.

**Verification and symbolic control:**
- CPU only: about 0.24 CPU core-h per 710-theorem symbolic run.
- Cold full-file verification adds about 1–2 s per found proof.

## 4. Eligibility

The 710-theorem panel (`p2_dev800.jsonl`, harness v2 prefix-state eligible) stays as it is. The locked test,
miniF2F-test and the Track C reserves stay closed.
