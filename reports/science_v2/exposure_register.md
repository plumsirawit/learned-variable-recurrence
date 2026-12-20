# Cross-agent exposure register (Science v2 + Track D + Track C)

Reconciled 2026-12-20 ~23:00 CET by Science (Claude). Sources:
- the Science records (STATUS.md, reports/prover/*, preregistration.md);
- Track D's `reports/track_d/confirmation.md`, `STATUS.md`, `datasets/README.md` and the exposure handoff
  (branch track-d-engineering @ 4be25b3);
- the Track C manifests and README.

This file supersedes §2 of research_gate.md. Rows marked **[TD to confirm]** quote Track D documents, and Track D
is asked to correct them through GitHub (handoff 2026-12-20_publication_synthesis.md).

**Status of every protected evaluation: CLOSED.** That covers the Mathlib locked test, miniF2F-test, the Track C
reserves, PutnamBench, Track D's 516 unused development roots and every other protected split. No agent opens them
without a separately frozen confirmation approved by the owner.

## 1. Evaluation populations

| population | opened by | what was run (dates) | exposure class | allowed use from now |
|---|---|---|---|---|
| **Mathlib locked test** (4,680 theorems, held-out files of the project split) | Science | M4 v0/v1 policies and the one-shot portfolio (16 Dec); portfolio + grind 176; Q1/Q1c GR-2M vs GR-5M; P2 final, v1 / C / EI-r2 × atomic and +auto (18 Dec; EI-r2 182 vs C 149) | **Repeatedly exposed** (≥ 4 studies on one policy line; each after dev selection) | Closed. Historical numbers reported as "previously exposed"; never confirmatory. |
| **miniF2F Test** (244) | Science | v0/v1 neural search (16 Dec); portfolio + grind 93; BFS-Prover-V2-7B 127; Goedel-Prover-V2-8B pass@8 152 (union 163) | **Exposed** (our policies and 2 external baselines, no tuning on it) | Closed. Historical replication target only, reported separately if ever authorized (Track D protocol step 1). |
| **miniF2F Valid** (244) | Science and Track D | Science: portfolio + grind 91 (16 Dec). Track D D0: Kimina Distill / RL single draws 79 / 87, symbolic 94, union 122 (137 after a post hoc syntax-filter expansion), pilots @4 and @8, cutoff study E3/E4 (191 truncated cases), repeated validation runs **[TD to confirm counts]** | **Heavily exposed**; decision-informing for Track D baselines. *Correction: research_gate.md §2 had "lightly exposed (portfolio only)", which missed Track D's runs.* | Development only. |
| **Science dev panel** (800 dev theorems, 710 searchable, p2_dev800) | Science | every Science decision since 17 Dec: P2 selection, harness v2, R-tok, S3, B0, C0. ≥ 30 full searches; union of 13 runs 182 | **Development by design; heavily reused** | Development. Intervals are conditional on these decisions and not adjusted for selection (Track D's caveat applies equally). |
| **Track D main and second panels** (512 dev roots each) | Track D | most D1 decisions, E20–E61 **[TD to confirm]** | **Development; heavily reused** (Track D confirmation.md) | Development. |
| **Track D E13b panel** (768 dev sites) and other fresh-by-root dev slices | Track D | E12/E13b and successors | Development | Development. |
| **Track D unused dev roots** (516) | nobody | — | Unopened | **Closed** (Track D reserves them). |
| **Track C reserves** (501 files) | nobody (contents) | — | Contents unopened, but **not independent of training** (§2) | **Closed.** Not usable as an independent confirmation population. |
| **Synthetic LVR suites**, locked IID/OOD (v1, v2-B/C/D) | Science | opened per preregistered study behind `LVR_OPEN_TEST=1` (11–15 Dec) | Exposed per study | Closed; disclosed per study in preregistration.md. |
| **PutnamBench** | nobody | — | Unopened | Closed (Track D). |

## 2. Track C reserves are not independent of historical training

- **Definition.** The reserves are the last 501 files of the C21 ranking over **pinned train-split filenames**
  (track_c/README.md §C21; Track D datasets/README.md: "rank all pinned train filenames … all 501 reserves have
  higher subset rank"). They were defined on 19 Dec.
- **Science training includes them by construction.** Every Science policy trained on the full train split
  (504,596 human goal–tactic pairs; ret_v0 split) before 19 Dec, and the split has no reserve exclusion. That
  covers M4 v0/v1, Q1–Q3, the P2 control and EI-r1/r2, the R-tok models, S3 and the C0 models (20 Dec). It follows
  that the human proofs of the reserve files' declarations were in the supervised data of all these models.
  We did not enumerate the reserve list to count the overlap, because that would itself be reserve work.
- **Other routes into the reserves:**
  - P2's EI pool searched train-split theorems (rounds 1–2), so verified self-generated proofs of reserve
    theorems may be in EI-r1/r2 training data.
  - Track C's 563k failed and 57k applicable attempts came from train-split searches.
  - Retrieval premise indexes (Q2) cover accessible Mathlib, which includes reserve-file declarations used as
    premises by other files.
- **Track D.** Data v2 (242,041 pairs) excludes the reserves by rank. It is still open **[TD to confirm]** whether
  the E23 Mathlib source pretraining blocks, E29 kernel blocks, E31 definitions/documentation and E50 obligations
  exclude reserve files.
- **External models.** Mathlib is public. Goedel-Prover-V2/V3, BFS-Prover-V2, Kimina and the DeepSeek teachers
  were very likely pretrained on Mathlib versions containing these files, and in Goedel-V3's case trained on
  Lean-agent trajectories over related corpora.
- **Consequence.** The reserves can serve at most as a **seen-file transfer** population for models that provably
  excluded them (Track D Data v2 students, if their pretraining also excluded them). They cannot confirm any
  Science policy, and cannot support "unseen theorem" claims for any external baseline.

## 3. Training sources, teachers and other assets

| asset | used by | exposure note |
|---|---|---|
| Mathlib train split (ret_v0, 504,596 pairs) | Science, all policies | Contains the reserve files (§2). Dev and test files excluded by the project file split. |
| Track D Data v2 (242,041 pairs; reserves excluded) | Track D | Goal-level Jaccard ≥ 0.9 screen against 5,847 dev roots. Semantic duplicates and shared proofs not ruled out (their own caveat). |
| Formal pretraining streams E23 / E29 / E31 / E50 | Track D | Reserve exclusion to be confirmed **[TD]**. E50 is screened against the human prompt list; earlier proofs can contain human action substrings (their caveat). |
| Teacher trajectories (E11), Goedel-V3 import (planned) | Track D | Teacher pretraining contamination unknown. V3 task sources: NuminaMath-LEAN, Nemotron-Math-Proofs-v1, Palomar. Overlap with miniF2F and Mathlib test files must be screened before any use **[TD]**. |
| EI verified proofs (P2 rounds 1–2) | Science | From train-split theorems; may include reserve theorems. |
| S3 / C0 dev searches | Science | Dev only. Found proofs are **not** used for training. |
| Public benchmark solutions (miniF2F solutions on GitHub, papers) | external | Present in web pretraining of external models; affects external baselines on miniF2F. |
| Manually viewed examples | both | Science viewed dev and train examples during debugging, and test aggregates only. Track D records manual views in its ledger **[TD]**. |

## 4. Toolchain pins (needed for any joint result)

- **Science:** Lean `v4.37.0-rc2`, Mathlib rev `v4.37.0-rc2`, REPL `7cd717a` (reports/environment.md).
- **Track D:** Mathlib source pinned at `0c200c9b` (datasets/README.md).

Whether these are the same tree is **[TD to confirm]**. A joint table is valid only on one pin, or with a
documented re-run.

## 5. Rules going forward (both tracks)

1. Every new evaluation is appended here (date, agent, population, models, budget, purpose) before it runs.
2. "Fresh by root" panels drawn from the dev split are development data, not confirmation.
3. Confirmation needs a population that is independent of **all** training streams of **all** compared models,
   including teachers, as far as can be established, with residual overlap disclosed (Track D confirmation.md
   step 2).
