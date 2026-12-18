# Track C handoff: ribeiro (Claude Code) to Euler (Codex)

Written 18 Dec 2026 19:57 CET by the ribeiro agent, at the owner's reorganization of 18 Dec 2026.

**Scope.**
- From now on, Codex owns the scientific direction of Track C: novel and more scalable reasoning architectures, failure-conditioned memory, H1–H4.
- Ribeiro keeps:
  - the practical prover (data, training, retrieval, decoding, search, verification, expert iteration, evaluation);
  - Track B baselines;
  - harness v2;
  - the new tokenization/representation priority;
  - `main` and the shared infrastructure.

**Coordination.**
- Codex works on the branch `track-c-euler`.
- GPU-ready experiments for ribeiro (1× L40S 46 GB) go in `reports/handoff/proposals/<date>_<slug>.md` on that branch. Each proposal states:
  - motivation;
  - arms and controls;
  - cost (GPU-h, Lean calls, wall time);
  - falsification criteria;
  - the exact commands or spec.
- Ribeiro checks the branch every cycle and gives up to ~20% of its GPU time to strong proposals, without interrupting higher-priority jobs.
- Results come back as Markdown reports plus commits.
- Neither agent force-pushes or rewrites the other's files. Shared files (`scripts/m4_search.py`, `lvr/lean_repl.py`) change only on `main` by ribeiro; Codex proposes changes as patches in a proposal.

---

## 1. Hypotheses and roadmap (state at handoff)
Sources: `reports/roadmap_tracks.md` (DRAFT v1, sections 0b and 1), `reports/prover/trackC_feasibility.md`, `reports/lit/gaps.md`.

| id | hypothesis | status | closest prior | key falsifier |
|---|---|---|---|---|
| H1 | A learned latent memory across the nodes of one search, updated by Lean outcomes, beats independent resampling at matched Lean calls and FLOPs | Designed, not run; data exists (v1 harness, see section 4) | VERITAS, COPRA, Fix-Not-Resample, **Repair/Retry (negative: history conditioning 24.5% vs resampling 75.3%)** | M ≤ R or F at matched compute; M ≈ M-other (memory fed another theorem's failures); gain vanishes when R gets M's FLOPs as extra samples |
| H2 | A cheap applicability/effect predictor saves Lean calls; reinvesting them raises solve rate | Offline pilot done (section 3); online not run | 3D-Prover (established), JEPA-Lean (negative as value), LEVER, BudgetPV | No solve-rate gain at matched wall time over **logp + lexical** |
| H3 | Hierarchical micro-strategies on long primitive trajectories | Parked: no long-horizon testbed | Nazrin (code not released) | Macros do not cut decisions per proof at matched compute |
| H4 | Learned variable recurrence / weight tying | Null so far; folded into H1 as the memory-update cell | Looped LMs (Ouro, Huginn); no Lean application found | Tied = untied at matched parameters (already observed, Q2) |

**Arms planned for H1:** R (resampling), T (text history of failures and errors), F (1-shot repair), M (latent memory), M-other.
- Plus two cheaper baselines added after the data checks: a **lexical filter** and **logp thresholding**.
- Bases: our 5M char-level policy **and** BFS-Prover-V2-7B (adapter). A weak base makes memory effects invisible.

## 2. Completed results (positive / negative / inconclusive)
- **Positive: P2 verified expert iteration** (locked Mathlib test, 4,680 theorems, harness v1; `reports/prover/p2_protocol.md`).
  - **+auto track:** EI-r2 182 vs step-matched control 149; McNemar 51/18, p = 1e-4.
  - **Atomic track:** 15 vs 15, not shown.
  - **Mechanism:** mostly learning *when to call automation*: first-tactic `grind` 26 to 58; 21/51 gains are one-liners.
  - This is a training-recipe effect, not an architecture effect.
- **Null: earlier architecture questions** (before P2; `reports/` Q1/Q2 files).
  - Retrieval, width scaling (Q1c) and weight-tied recurrence (Q2) were null or negative at 5M.
  - Caveat: there was asymmetric optimization effort in Graph-2M vs Graph-5M. The owner flags it; any re-test needs symmetric lr search.
- **Track B baselines** (miniF2F-test, 244 problems; `reports/baselines/plan.md`):
  - BFS-Prover-V2-7B in our best-first harness, 32 expansions × k 8: **127/244 (52.0%)**;
  - portfolio+grind: 93;
  - our neural policy: 64;
  - Goedel-Prover-V2-8B whole-proof pass@8: running at handoff; 141 of 224 attempted solved so far. The final number will be in plan.md.
- **Inconclusive: base-policy quality.**
  - The v1 5M char policy applies only 7.6–11% of sampled tactics.
  - About 99% of failed searches end with an empty frontier, so search ordering has ~1% headroom.
  - Candidate generation is the bottleneck.

## 3. H2 offline filtering (`scripts/h2_offline.py`; results in `trackC_feasibility.md`)
- **Setup.** Held-out by file (80/20). Harness-v1 phantom failures removed. Records: atomic 313k, +auto 251k, ~10% applicable.

| filter | AUC | failing calls skipped @95% recall | @99% |
|---|---|---|---|
| policy logp | 0.854–0.858 | 57–59% | 35–43% |
| linear, hashed tactic/goal features + logp | 0.934 | 71% | 45–52% |
| conservative lexical (unknown term names) | – | 23–30% at recall 99.7–99.8% | – |

- **Limitations.**
  - Applicable is not useful.
  - Lean time per call is very uneven (aesop/grind time-outs). Per-call time is logged only from 18 Dec 19:00 on (field `t`).
  - The records come from v1 states and v1 policies.
  - Near-duplicate (goal, tactic) pairs exist.
  - Theorems within a file share the split; files do not.
- No online search result exists yet.

## 4. Harness-v1 artifact and the v2 correction (affects all Mathlib-split numbers)
- **Artifact.** Proof states from the Lean REPL's `allTactics` file mode **lack the file's own earlier declarations**. For example, `unfold logDeriv` gives "Unknown identifier" inside `Mathlib/Analysis/Calculus/LogDeriv.lean`.
  - It accounts for 7.3% (atomic) / 13.3% (+auto) of failed attempts.
  - 41% / 57% of searched train theorems hit it, and almost none of those were solved.
- **v2 fix** (`scripts/m4_search.py`, spec `"states": "prefix"`; function `prefix_states`).
  - Elaborate the file prefix chunk by chunk as REPL commands, cutting at the blank line before each target declaration.
  - Then open the declaration header with `:= by sorry` in that environment.
  - If that fails, fall back to the v1 state; the per-theorem result field `prefix` says which was used.
- **Pilot** (portfolio+grind on dev, 710 theorems): **18 to 79 verified** (+61 / −0). No new false positives; same expansions per second. The prefix state builds for 687/710 theorems.
- **Rules.**
  - Every new Mathlib experiment uses v2.
  - Frozen P2 numbers stay as reported. Their comparisons are valid because the arms shared the harness; the absolute rates are lower bounds.
  - Re-evaluation of the six P2 policies on dev under v2 is queued on ribeiro.
- **Consequence for track C data.** The round-2 failure dataset is v1 data.
  - Phantom failures (an unknown constant not named by the tactic) must be filtered; see `h2_offline.py`.
  - Better: regenerate with v2 states plus timing.
- **Other REPL limitation.** For `rw [bad]`, `have` and similar tactics, the REPL returns only "internal exception abortTactic" and drops the diagnostic (~24% of failures). Recover it by re-elaborating offline in command mode.

## 5. Datasets, artifacts and regeneration
**Committed to git** (available to Codex): all `scripts/`, `lvr/`, `configs/` and `reports/`, including the literature database `reports/lit/papers.jsonl` (36 entries, all abstract-verified) and `reports/lit/review.md` / `gaps.md`.

**Machine-local on ribeiro** (`/tmp/lvr-spongn`, ephemeral, NOT in git; transfer on request by scp, with sha256 manifests):

| artifact | path | size | regenerate with |
|---|---|---|---|
| Lean 4 v4.37.0-rc2 + Mathlib + REPL (7cd717a) | `/tmp/lvr-spongn/lean`, `elan`, `cache` | large | `scripts/setup_lean.sh` |
| Mathlib tactic traces | `/tmp/lvr-spongn/traces` | large | `scripts/trace_mathlib.py` (REPL allTactics; goal *text* is unaffected by the v1 artifact) |
| (goal, tactic) dataset; train/dev/test split by sha1(module) mod 100 (<90 train, <95 dev, rest test) | `/tmp/lvr-spongn/mathlib_ds` | 113 MB | `scripts/mathlib_dataset.py`, `scripts/theorem_lists.py` |
| P2 pool (20k train theorems), dev800 | `mathlib_ds/p2_pool.jsonl`, `p2_dev800.jsonl` | 1.5 MB | (committed protocol: p2_protocol.md) |
| Exported Mathlib/core declarations (444k names + types) | `/tmp/lvr-spongn/premises/premises_all.jsonl` | 29 MB (+ `premises.jsonl`) | `scripts/export_premises_all.lean` |
| Round-2 tree dumps (train split, log_fail) | `/tmp/lvr-spongn/runs_p2/round2/{atomic,auto}/trees_*.jsonl.gz` | 35 MB | `scripts/p2_round.sh` with `LOG_FAIL=true` |
| Failure dataset (attempt records) | `/tmp/lvr-spongn/trackC/r2_{atomic,auto}_attempts.jsonl.gz` | 21 + 17 MB | `scripts/fail_extract.py OUT TREES...` |
| Our policies (5M char-level; v1, C, EI2) | `/tmp/lvr-spongn/runs_m4/{tg_*_v1,p2C_*,p2EI2_*}` | 20 MB each | `scripts/train_tacgen.py` + configs |
| Open checkpoints | `/tmp/lvr-spongn/models/{BFS-Prover-V2-7B,Goedel-Prover-V2-8B}` | 15–16 GB | Hugging Face (public) |

**Schemas.**
- **Tree dump** (one line per theorem): `{file, decl, decl_line, nodes:[{id, parent, tac, logp, cum, depth, goal, ngoals, expanded, t}], closer:{parent, tac, logp, t}|null, fails:[{node, tac, logp, msg, t}]}`. `t` is present from 18 Dec 19:00.
- **Attempt record:** `{file, decl, node, depth, goal, tac, logp, ok, msg|child_goal, on_path, solved, t}`.
- **Search result:** `{file, decl, decl_line, solved, proof, exp, s, stats, verified, verify_log?, prefix?}`.

**Reproducible commands** (ribeiro paths; on Euler, set up Lean with `setup_lean.sh` first):
```
# v2 portfolio baseline on dev (CPU)
bash scripts/harness_v2_pilot.sh
# failure data with v2 states + timing for one policy (train pool), then extract
LOG_FAIL=true  # see scripts/p2_round.sh; add  "states": "prefix"  to its SPEC
python scripts/fail_extract.py OUT.jsonl.gz /path/trees_*.jsonl.gz
# H2 offline
python scripts/h2_offline.py auto    # or atomic
```

## 6. Open questions and pending experiments (now Codex's to prioritise)
1. Regenerate failure data with v2 states, per-call time and recovered abortTactic diagnostics, ideally also from BFS-Prover-V2-7B (stronger base). Ribeiro can run the GPU part on request.
2. H2 online: does a logp + lexical + learned filter raise the solve rate at matched wall time on dev (v2)?
3. H1 minimal pilot: a memory over the failure buffer of one search vs resampling vs text history, on the 7B base with a small adapter. Does M beat M-other?
4. Does any of this survive when the base is the EI-r2 policy, which already learned when to call automation?
5. Scaling: every architectural claim needs ≥2 model sizes and a budget curve.

## 7. Shared infrastructure and interfaces
- `lvr/lean_repl.py` (`Repl`: `command`, `start_goal`, `tactic`, `_send`).
- `scripts/m4_search.py`:
  - best-first search;
  - spec-driven via JSON: `policy`, `track`, `k`, `temp`, `max_exp`, `max_s`, `tac_timeout`, `dump`, `log_fail`, `states`, `extra`;
  - policies: `Policy`, `PtrPolicy` and `VLLMPolicy` for open checkpoints.
- `scripts/minif2f_search.py` (miniF2F; standalone statements, unaffected by the v1 artifact).
- `scripts/wholeproof_eval.py` (whole-proof pass@n with vLLM).
- `scripts/run_queue_gpu.py` (GPU job queue).
- Ribeiro conventions:
  - bulky files in `/tmp/lvr-spongn`;
  - jobs in tmux session `lvr-jobs`;
  - search isolation (one policy on the GPU at a time for wall-clock searches);
  - symmetric tuning;
  - dev selection, then a locked test.
