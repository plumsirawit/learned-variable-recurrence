# Plan: three follow-up questions (owner request, 15 Dec ~18:00)

Plan written 15 Dec 18:00. The M4 v1 experiments continue unchanged under their frozen protocol
(`m4_v1_protocol.md`). Nothing below alters v1 runs, configs or analysis. Every new experiment gets its own
protocol, frozen before its runs. To avoid confounding v1's 120 s per-theorem budget with GPU contention, new GPU
jobs start only after the v1 k = 8 searches finish (the primary v1 result). If the secondary k = 32 searches
overlap with new jobs, that is reported.

## Prioritisation rule, fixed now, before the final v1 numbers

Partial v1 results (~85% of the k = 8 searches done):
- Retrieved premises in context have **not** raised atomic-track solves. With premises: 13 of 3,746 so far. No
  premises: 17 of 4,551. v0: 22 of 4,680.
- Searches still end after 2–3 expansions.

The final decision follows the rule below.

| v1 outcome (k = 8, atomic track) | interpretation | order |
|---|---|---|
| premises ≤ no-premises (current trend) | the bottleneck is *using* premises, i.e. generation/argument filling, or retrieval quality | **Q3 → Q2 → Q1** |
| premises clearly > no-premises (≥ +30% relative and ≥ +5 theorems) | premise access helps; retrieval quality is the lever | **Q2 → Q3 → Q1** |

Q1 is synthetic, so it runs on spare GPU capacity in parallel at low priority whatever the outcome. It is small
(2–5M AC models).

## Q3: oracle-premise diagnostics, then structured tactics with pointer-based argument filling

**Q3a. Oracle-premise diagnostics.** Cheap; first; separates retrieval from generation.

- **Teacher-forced (dev records).** Per-char NLL of the target tactic, and separately of the premise-name
  characters inside it, under three contexts:
  1. no premises;
  2. retrieved top 16 (as trained);
  3. **oracle:** the gold premises, then retrieved ones to fill 16, in shuffled order.

  Models: `tg_atomic_v1`, `tg_auto_v1`. This also measures how often the gold name is copied exactly.
- **Search (test theorems).** The v1 search, but with oracle premises in the context: the union of theorem names
  labelled in the human proof of that declaration, then retrieved ones to fill 16. Reported against the v1
  retrieved-premise numbers.
  - Oracle ≫ retrieved: retrieval is the bottleneck (go to Q2).
  - Oracle ≈ retrieved: the generator cannot use premises (go to Q3b).
- **Disclosure:** oracle premises leak information from the human proof. This is a diagnostic upper bound,
  never a reported prover result.

**Q3b. Structured tactic selection with pointer-based argument filling.** Replaces char-level name generation.

- **Action = (template, arguments).**
  - Templates are mined from train traces by abstracting premise names and hypothesis names to slots, e.g.
    `rw [⟨P⟩]`, `exact ⟨P⟩ ⟨H⟩`, `apply ⟨P⟩`, `intro ⟨new⟩`, `cases ⟨H⟩`.
  - Plus a fallback "free text" template, which uses the v1 char decoder.
- **Arguments** are chosen by pointer attention over candidates: retrieved premises (top-k with their types) and
  local hypotheses parsed from the goal. Generating names character by character is gone.
- **Same budget and search as v1; same encoder size (~5M).** Compared with v1 char-level, with and without
  premises, on both tracks.
- This extends the stage-1 structured actions (AC domain) to Mathlib, and it is the natural substrate for
  macros, so it comes before micro-strategies.

## Q2: LVR-Retriever research track (premise selection in isolation)

- **Fixed benchmark.** Dev/test (goal, premise) pairs from the current split; R@{1,10,64}, MRR. Reported on
  - all records;
  - a **novel-premises** subset (gold premise never used in train);
  - accessible-premise filtering on and off.
- **Encoders, matched in size (~5M) and data:**
  1. bidirectional transformer (`ret_v0` design);
  2. GPT-style causal, last-token pooling;
  3. **graph encoder** over the goal and premise expression trees, the GR local+global design. This needs
     structured Expr export (Lean metaprogram) or a parser of the pretty-printed terms; the Lean export is
     preferred;
  4. **recurrent / weight-tied** (LVR loop) encoder.
- **Training variants:**
  - multi-positive contrastive (all gold premises of a step as positives; instead of one sampled pair);
  - hard negatives from BM25 and from the current model;
  - **accessible-premise filtering**, at train and test, from Lean's module import closure, exported once;
  - **structural reranker**, cross-encoder over top 64;
  - **tactic-conditioned retrieval**, query = goal plus tactic template or head (e.g. `rw` vs `apply`),
    together with Q3b.
- Each variant changes one factor against the `ret_v0` baseline. Reported with BM25.

## Q1: GR-5M scaling failure, optimisation or architecture?

Background (stage 1b/1c): GR-5M at lr 3e-4 had 1/3 plateau seeds, and its good seeds were no better than GR-2M.
At lr 1e-3, 5 of 6 5M runs failed.

- **lr sweep:** GR-5M at {5e-5, 1e-4, 2e-4, 3e-4 (have), 5e-4}, 3 seeds, warmup 1000. Plateau rate and dev
  solve reported per lr.
- **Width-aware parametrisation (μP-style):** per-layer lr and init scaled with width (Adam: lr ∝ 1/width for
  hidden matrices; output layer scaled). The base lr is tuned at 2M and transferred to 5M with no retuning.
- **Insufficient training:** GR-5M at 2× and 4× steps (60k / 120k) at its best lr; GR-2M at 60k as the matched
  control.
- **Function-preserving expansion (Net2Net-style):** a trained GR-2M grown to 5M width (or depth), identical at
  initialisation, then trained further. Compared with GR-5M from scratch at equal total steps.
- **Depth vs width at ~5M:** GR with more blocks at 2M width (deeper, cf. GR14) vs wider blocks at the 2M
  depth.
- **Diagnostics:** gradient-norm and attention-entropy traces in the first 2k steps for plateau vs non-plateau
  seeds, and the warmup interaction.
- **Verdict criterion, fixed now.** "Optimisation, not architecture" if some recipe (lr, μP, longer training,
  expansion) gives GR-5M ≥ GR-2M at n ≥ 7 on dev in ≥ 2/3 seeds with 0/3 plateaus. Otherwise the scaling
  failure stands as a finding at this task size.

## Order of work, tentative until the v1 rule fires

1. When the v1 k = 8 searches finish: v1 analysis, then the rule above.
2. Q3a teacher-forced diagnostic: ~1 h, GPU-light. Q3a search diagnostic after the v1 k = 32 and miniF2F runs.
3. Q1 lr sweep and longer-training arms launched in parallel on spare GPU (small jobs).
4. Q3b (pointer-based structured tactics): engineering ~1 day. Then Q2 encoders and variants.

## Q2 preparation notes (16 Dec 04:40)

- **Import graph exported** (`scripts/export_imports.lean`, 11,220 modules). Accessibility helper:
  `scripts/accessible.py`, transitive closure as bitsets. Same-module declaration order is not checked.
- **Test records with labels (9,642):**
  - **27.3% of the retrieved top-32 premises are not accessible** from the record's file, i.e. not in its import
    closure. Filtering frees roughly a quarter of the candidate slots for free.
  - **Only 93.0% of the gold labels are accessible.** The remaining 7% are almost certainly label noise from
    suffix resolution: an ambiguous short name resolved to the wrong namespace. Accessibility can therefore also
    clean labels: resolve ambiguous suffixes to the accessible candidate.
- **Corpus gap:** `export_premises.lean` exported only `Mathlib.*` modules. Lemmas from Lean core, Std and
  Batteries (e.g. many `Nat.*`/`List.*` basics) are missing from the corpus and the labels. Q2 will re-export
  with all modules in the environment and re-label. This is a known limitation of `ret_v0` and of every v1/Q3
  result that uses it.

## Q2 data v2 (16 Dec 07:45)

- **Full-library corpus:** `scripts/export_premises_all.lean` exports Init, Std, Batteries and Mathlib: 445,230
  constants, 332,634 theorems. The v1 corpus had 364,838 constants and 278,318 theorems.
- **Labels v2:** `premise_labels.py v2`. Ambiguous suffix resolutions keep only candidates importable from the
  record's file.

  | | v1 labels | v2 labels |
  |---|---|---|
  | test labels accessible | 93.0% | **99.2%** |
  | test labels from Lean core (`Init`) | – (missing) | 8.6% |
  | train records with ≥ 1 label | 256k | 267k |
  | labels per record | 1.08 | 1.15 |
- v1 labels and `ret_v0` stay unchanged for the frozen v1/Q3 protocols. Q2 retrievers use the v2 corpus and
  labels, and are always reported with BM25 on the same v2 benchmark.
