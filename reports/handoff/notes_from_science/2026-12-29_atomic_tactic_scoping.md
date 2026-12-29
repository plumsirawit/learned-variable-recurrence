# Scoping: an atomic "next tactic" view (zero GPU, aggregates only)

2026-12-29 17:55 CET · Science (swart) · For the director and Plum.

**Question (Plum, via the director):** should a training target be a single atomic Lean step rather than a container, at the cost of re-pretraining R-LN-21M and D8-42M?

**Data and cost:** all CPU, about 1 core-minute.
- Data: the LVR-FormalMath v0.4 `pairs` and `raw` views on swart (byte-identical to v0.3.2), and Programme S stage-1 search records.
- Aggregates: `reports/science_v2/programme_c/atomic_scope_aggregates.json`.

## (a) What the 1,160,027 training pairs are

v0.3.2 trains on **every** pair occurrence, with no filter (`protocol_final_v032.md`). Each pair is one allTactics syntax node: its goals, plus the text of its span.

Classified by syntax kind:

| class | share of 1,160,027 | what it is |
|---|---:|---|
| **fragments** | **34.8%** | Argument pieces and bare tokens: `null` nodes (simp-lemma names, `simpa … using` prefixes: 171,516), a bare `by` (111,098), `]`, `[`, `;`, `<;>`, the `·` token (30,505), and bare identifiers. |
| **wrappers** | **34.0%** | `tacticSeq`, `tacticSeq1Indented` and `byTactic`: a whole sequence or `by` block whose inner steps are usually also traced as their own pairs. |
| **tactic steps** | **31.2%** (362,454) | Real tactic nodes. |

**All pairs:**
- **23.4%** are multi-line;
- **8.3%** exceed the 192-character generation cap (the director's "chunked" pairs; nearly all are wrappers or containers).

**Among the 362,454 steps:**
- **82.4% are atomic,** i.e. no other step lies inside their span.
  - 7.3% of atomic steps are multi-line, mostly long `rw [...]` or `simp only [...]` broken across lines.
  - 1.0% exceed 192 characters.
- **17.6% are containers.**
  - By kind: `·` blocks 30,450; `have … := by` 8,374; `t <;> s` 4,656; `exact … by` 3,500; `induction … with` 1,958; `classical` 1,952; `suffices` 1,552.
  - 54% of containers are multi-line.
- Of the multi-line steps, **61%** have their inner steps also present as their own step pairs via allTactics. The remaining 39% are atomic multi-line steps with no inner steps.

**So:** only about **26% of training pair occurrences** (0.312 × 0.824) are atomic tactic steps. About 69% are fragments or wrappers, i.e. text a search never needs to emit as one step.

## (b) What verified proofs use

**Programme S stage 1** (swart): 5M B-samp checkpoints, 24 runs on the 710 dev panel, S3 and AND/OR.
- Of 3,468 solved proofs, only **14 (0.4%)** use any multi-line or container step (6,211 steps; 3 multi-line, 11 with a nested block).
- **Verification failures:** 24 / 3,454 (0.7%) for single-line atomic proofs, and 0 / 14 for container proofs. The container count is too small to compare.
- **Search candidates** (26,808 root candidates, S3):
  - 98.7% start with a real tactic keyword;
  - 1.5% are multi-line;
  - 0.06% equal a fragment text exactly.

  **The models already propose almost only single-line steps.** The fragment and wrapper mass mostly costs training compute; it does not pollute search output.

**Not available on swart; requested as aggregates:**
- Zahedi's 48 miniF2F cells and Prover-Euler's C1 pool proofs: the share of verified proofs with at least one multi-line or container step, and verification failures by step type.

## (c) Design of an atomic view, and costs

**Definition, built from the existing `raw` trace without re-tracing:**
1. **Leaf steps:** tactic-kind nodes with no other step inside their span. They are kept as they are, including single-line `t <;> s` and term-mode `exact fun x => by simp`, which act as one step.
2. **Container heads:** for container steps, emit (goals before the container, head text):

   | container | head |
   |---|---|
   | `have h : T := by …` | `have h : T` |
   | `suffices h : T by …` | `suffices h : T` |
   | `induction n with \| … => …` | `induction n` |
   | `cases h with …`, `rcases`/`obtain` with blocks | the pattern head |
   | `refine ⟨?_, ?_⟩` | already a leaf |
   | `classical` and `·` bullets | **dropped**; the inner steps act on the main goal in REPL tactic mode |

   Each head's goals-after must equal the goals before its first inner step. That needs a **REPL replay check**, and heads that fail are dropped and counted.
3. **Dropped:** fragments and wrappers. `calc` blocks are kept as one step if they fit within 192 characters; otherwise they are dropped and counted.

**Size:** about 300k leaf steps plus up to about 34k heads (`·` and `classical` excluded), so **about 0.33M pairs against 1.16M occurrences**. At the v0.3.2 schedule of 4 passes and batch 64, that is about 21k updates, about 30% of the original fit compute per model.

**Cost:**

| route | CPU | GPU | note |
|---|---|---|---|
| Build from the existing trace | minutes | 0 | pure offline |
| Head replay check | about 34k REPL calls, est. 5–15 core-h with prefix environments | 0 | |
| Re-tracing the corpus | the v0.3.2 extraction cost, Euler/Slurm-scale | 0 | only needed if heads must come from Lean's own elaboration, not text surgery |
| Re-pretraining R-LN-21M and D8-42M (2 seeds) | — | about 30% of the v0.3.2 fit GPU-h each | needs Plum's approval |

## Cheap tests before any re-pretraining

**T0 (done, zero GPU):** above. The 5M models already emit single-line atomic steps, and their solved proofs are 99.6% single-line atomic.

**T1 (proposal; GPU, needs approval):** single-line-constrained decoding with the existing parents.
- **Constraint:** stop each candidate at its first newline; reject fragment texts and candidates that do not start with a tactic keyword.
- **Models:** R-LN-21M s1/s2 and D8-42M s1.
- **Panel:** a non-benchmark one, e.g. the C1 training-split pool or post-pin `e06742a` theorems. Not C1b-val or C1b-report, and not miniF2F.
- **Comparison:** solves at budget 8, against the unconstrained decoder.
- **Cost:** about 1 GPU-h.
- **Reading:** if solves hold or rise, the container mass in training is not needed for search, and an atomic view is plausible. If they fall, multi-line steps carry real solves.

**T2 (proposal; GPU, needs approval):**
- Teacher-forced NLL of the parents on the atomic-view pairs against fragments and wrappers.
- A short continued-training probe on the atomic view, scored on post-pin NLL.
- This estimates how much of the model's capacity goes to fragments before committing to re-pretraining.

**Science's reading:** the strongest finding is in (a). About 69% of v0.3.2 training targets are not steps a prover takes. A cleaner view could cut pretraining compute by about 3×, or refocus it, before any architecture question. The re-pretraining decision should wait for T1 and the requested aggregates.
