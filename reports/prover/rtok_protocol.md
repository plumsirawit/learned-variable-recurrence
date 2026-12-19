# R-tok protocol, stage 1: lexical representation vs characters vs learned subwords (DRAFT, 18 Dec 2026 20:00 CET)

**Question.** With the backbone, data, steps and search held fixed, does a deterministic Lean-native lexical tokenization (L) prove more held-out theorems than characters (C) or a learned BPE of equal vocabulary (B)? At what training and inference cost?

**Scope.** Stage 1 tests only the lexical intervention: no identifier classes, pointers, structure or grammar constraints. Those are later stages, run only if stage 1 warrants them (rtok_audit.md section 3).

## Arms (+auto track first; atomic follows for the winner and C)
| arm | tokenization | vocab | goal window |
|---|---|---|---|
| C | characters (v1: chars with count ≥ 20, about 1k) | ~1k | 1,200 chars (as v1) |
| S16 | leanlex + deterministic identifier segmentation (seg16; top-8k IDs + 8k segments; spacing rule + SPF; see rtok_audit.md section 5). lex16 (closed IDs) dropped: 57% spelling overhead. | ~17.8k | 416 tokens |
| S4 | seg4 (2k IDs + 3k segments), the parameter-matched secondary | ~6.8k | 416 tokens |
| B16 | byte-level BPE trained on the same train text (`tokenizers`), 16k merges plus the same special tokens | ~16k | 416 tokens |
| B4 | bpe4, the parameter-matched secondary control | 4k | 416 tokens |

- **Backbone.** The v1 TacGen (d320 L4 h8 ffn1280, RoPE, tied input/output embeddings) is identical in every arm. Non-embedding parameters (~4.9M) are matched exactly.
- **Embedding parameters** (V×320) are reported per arm: C ≈ 0.3M, L4 ≈ 2.2M, L16/B16 ≈ 5–6M. L4 is the near-total-parameter-matched check.
- **Recipe.** As tg_auto_v1: 30k steps, bs 64, warmup 1k, the same retrieved premises appended (k 16), seed 1.
- **Training data.** The same (goal, tactic) records; only encoding differs. Token counts differ by design, and training FLOPs are reported (positions × params).

**Symmetric tuning.**
- Every arm, C included, gets the lr grid {1e-4, 3e-4, 1e-3}. The existing tg_auto_v1 is the C/3e-4 point, retrained only if the recipe changes.
- Selection uses dev NLL per *character* of the tactic: total tactic NLL / tactic characters, comparable across tokenizations.
- Ties within 1% go to the lower lr.

**Evaluation.**
- **Primary:** verified proofs on dev800 (710 searchable) with harness v2 (`"states": "prefix"`), frozen M4 search (k 8, max_exp 32, max_s 120, tac_timeout 10), one policy on the GPU at a time.
- **Paired test:** exact McNemar, L vs C and L vs B.
- **Diagnostics:** applicability rate, NLL per character, decode steps per tactic, generation tokens/s, Lean calls, wall time, OOV/fallback rate, share of goals truncated.
- **Locked test (Mathlib test, v2):** only after stage 1 dev selection, and only for the selected L or B arm against C, in one pass.

**Decision rule.**
- **L supported** if L beats C on dev verified (McNemar p < 0.05) or matches C at ≥30% lower inference wall time.
- **"Native" specifically supported** only if L also beats or matches B. If B ≈ L, the gain is "subword compression", not "mathematically native".
- **Negative results are kept.**

**Compute estimate.**
- 12 training runs (4 arms × 3 lr), ~1–2.5 h each, 3 concurrent on the L40S: ≈ 10–12 GPU-h.
- Dev searches: 4 × ~0.5 h.

**Not in stage 1:** identifier classes / local-slot canonicalization, pointers, tactic structure, grammar-constrained decoding, syntax trees or Expr, and other architectures.

## Amendment 1 (2026-12-19 01:46 CET): pointer arm S16P, and the evaluation chain

Added after the stage-1 NLL diagnostic (rtok_audit §6). The diagnostic showed that most of the subword deficit is on
identifiers copied from the context. This arm is therefore **post hoc**: it was chosen after seeing dev NLL, and will
be reported as such.

- **S16P** is seg16 plus a copy mechanism over whole identifiers of the goal+premise context. It is the same TacGen
  with an extra copy query/key (d×d each) and a gate (d→1), about +0.2M parameters.
  - At every step a gate splits mass between the vocabulary and the context identifiers.
  - Copy attention is marginalised over the occurrences of each identifier. Keys sit on each identifier's last token.
  - Training sums both routes for each whole tactic identifier (canonical paths only, so dev_nll_char is an upper
    bound).
  - Decoding samples from the joint action space. A copy emits the identifier's tokens over the following steps.
  - Code: train_tacgen.encode_ptr / ptr_nll; m4_search.Policy._sample_ptr. Checks: with the gate closed, ptr_nll
    equals plain CE exactly; copy decoding emits whole multi-token context identifiers.
- Same lr grid {1e-4, 3e-4, 1e-3} and budget as S16. lr is picked by dev_nll_char (ties within 1% go to the lower lr).
- The comparison isolates the pointer: **S16P vs S16** (same tokenizer, same data, same steps).
- Evaluation chain (scripts/rtok_s1_search.sh): first the atomic EI2 dev_hv2 rerun; then dev800 v2 searches with the
  restart guard on, for the picked C, S16 and B16 (+auto, runs_p2/dev_rtok); then S16P training and its search. Each
  search has the GPU to itself.
