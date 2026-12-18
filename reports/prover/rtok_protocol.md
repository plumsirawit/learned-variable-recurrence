# R-tok protocol, stage 1: lexical representation vs characters vs learned subwords (DRAFT, 18 Dec 2026 20:00 CET)

**Question.** With the backbone, data, steps and search held fixed, does a deterministic Lean-native lexical tokenization (L) prove more held-out theorems than characters (C) or a learned BPE of equal vocabulary (B)? At what training and inference cost?

**Scope.** Stage 1 tests only the lexical intervention: no identifier classes, pointers, structure or grammar constraints. Those are later stages, run only if stage 1 warrants them (rtok_audit.md section 3).

## Arms (+auto track first; atomic follows for the winner and C)
| arm | tokenization | vocab | goal window |
|---|---|---|---|
| C | characters (v1: chars with count ≥ 20, about 1k) | ~1k | 1,200 chars (as v1) |
| L16 | leanlex: SYM table + top-16k IDs + NUM/HYG/FIELD/NL-indent tokens. OOV IDs fall back to `.`/`_` pieces from a 2k piece vocab, then characters. Spaces by the deterministic rule plus an explicit flip token where the rule is wrong (lossless). | ~19k | 416 tokens (≈ 1,200 chars at 2.88 chars/token) |
| L4 | as L16 with top-4k IDs (parameter-matched secondary) | ~7k | 416 tokens |
| B16 | byte-level BPE trained on the same train text (`tokenizers`), 16k merges plus the same special tokens | ~16k | 416 tokens |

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
