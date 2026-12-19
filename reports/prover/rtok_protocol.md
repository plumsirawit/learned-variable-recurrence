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

## Stage-1 decision (recorded 2026-12-19 08:21 CET)
Proof search on dev (rtok_audit §8): C 84, S16P 73, B16 63, S16 59.
- **L (S16) not supported.** It loses to C (p = 0.004) and does not beat B (59 vs 63, p = 0.68).
- **"Native" not supported.**
- S16P vs C is not significant (73 vs 84, p = 0.16), at 73% lower search wall time. This nominally meets the
  "match at ≥30% lower wall time" clause if "match" means not significant. It is **not claimed**, for three reasons:
  S16P is post hoc; it is 11 proofs behind; and its wall-time saving comes from queues emptying sooner, not from
  cheaper useful steps.

## Amendment 2 (pre-registered 2026-12-19 08:21 CET, before any stage-2 run): stage 2
Stage 1 located the subword deficit in copying identifiers and showed that a pointer recovers much of it. Stage 2
tests whether the pointer helps the **character** model and whether the arms are complementary at a matched budget.
Dev only; the same 710 dev theorems, +auto, harness v2, M4 settings, GPU alone under the lock.

- **S2a, budget-matched portfolio.** Each expansion draws k = 8 candidates: 4 from C lr1e-3 and 4 from S16P lr1e-3.
  Duplicate strings keep the higher log-probability; the queue is ordered by cumulative log-probability. The two
  models' scores are not calibrated against each other, so the ordering is approximate. Code: m4_search.MixPolicy
  (spec policy2, k1).
  - Primary comparison: verified proofs vs C alone at k 8 (84), exact McNemar.
  - The union of separate runs (104) is the ceiling, not a comparison.
- **S2b, character pointer CP.** The C recipe plus the same identifier copy route. Keys sit on the last character of
  each leanlex ID lexeme of the goal+premise context. Copy emits all of the identifier's characters. The loss sums
  canonical paths only, so it is an upper bound.
  - Checks passed: sequences are identical to plain encode; with the gate closed, ptr_nll equals CE (−321.59 both);
    on 64 dev examples, 97 of 379 tactic identifiers are copyable; copy decoding emits whole identifiers.
  - lr grid {3e-4, 1e-3}, the two best C points; 1e-4 is omitted to save shared GPU time. Selection by dev_nll_char.
  - Primary comparison: CP vs C on dev verified, exact McNemar.
  - Decision rule: "pointer helps chars" if CP > C with p < 0.05. If it is not significant, the result is reported
    as such, together with dev NLL.
- **Not run yet:** syntax-constrained decoding (S2c). It will be designed after S2a/S2b, using the Lean error
  classes of the failed candidates.
- **Compute:** S2a about 0.2 GPU-h; S2b 2 runs × ~3 h, concurrent, as one lock ticket. Separate tickets let Codex
  interleave.

## Amendment 3 (pre-registered 2026-12-19 10:28 CET): repeated search runs
A plain re-run of C lr1e-3 (same weights and settings; sampling is unseeded) proved **92**, against 84 the first
time. The two runs disagree on 46 theorems (19 / 27), and their union is 111. Single-run dev comparisons are
therefore dominated by search sampling noise (run-to-run SD of at least ~5 proofs).

- **Evaluation from now on: R = 3 independent search runs per arm.** This applies to C, S16P and CP; S16 and B16
  are not repeated, because they lose by large margins on both C runs.
- **Primary metric:** mean verified proofs per run.
- **Test:** a paired sign-flip permutation test over theorems, on the per-theorem solve counts (0–3), with 100k
  permutations, two-sided. McNemar on single runs is kept as a secondary statistic.
- Also reported: pass@3, i.e. the union over the R runs. This is a 3× search-budget number and is labelled as such.
- Already available: C × 2, S16P × 1, the portfolio × 1. Queued: C × 1, S16P × 2, and CP × 2 after its first search.
- Earlier single-run readings (rtok_audit §8–9) are kept as recorded but superseded by the R = 3 analysis.

## Result of Amendments 2–3 (2026-12-19 16:20 CET; scripts/rtok_rep_analysis.py → reports/prover/rtok_rep.json)
| arm | runs (verified / 710) | mean | pass@3 |
|---|---|---|---|
| C lr1e-3 | 84, 92, 87 | 87.7 | 125 |
| CP lr1e-3 | 81, 83, 86 | 83.3 | 118 |
| S16P lr1e-3 | 73, 68, 69 | 70.0 | 100 |

Sign-flip permutation (100k, two-sided): C − S16P +17.7 p = 0.0036; C − CP +4.3 p = 0.46; CP − S16P +13.3 p = 0.036;
C − mix (R 3/1) +0.7 p = 0.96; C − S16 +28.7 p = 0.0001; C − B16 +24.7 p = 0.0002.

- **S2b decision rule (CP > C, p < 0.05): not met.** The pointer does not help the char model (NLL 0.612 vs 0.609;
  search −4.3, n.s.).
- **Stage-1 S16P vs C:** now significant in favour of chars (it was n.s. on single runs).
- **S2a portfolio:** no gain over C.
- Search was not clock-limited in any arm: mean expansions on unsolved theorems 2.8–3.9 of 32, and no theorem hit
  max_s. Unsolved searches end because the frontier empties: every candidate fails in Lean.
- Deviations: the CP search crashed once at load and S16P rep3 once on GPU OOM. Both were fixed and the runs redone
  with identical settings; the crashed outputs are kept aside (rtok_audit §11–12).

**R-tok stage 2 is closed for S2a/S2b.** S2c (constrained decoding) stays a design item. §10 notes that its ceiling is
small, at about 15% (parse) + 18% (names) of real failures.
