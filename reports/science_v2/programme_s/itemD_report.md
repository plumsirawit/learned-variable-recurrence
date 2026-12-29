# Item D: teacher-scaffolded lemma pilot, report

**29 December 2026, 19:23 CET · Science (swart).**

**Preregistration:** [itemD_teacher_scaffold_prereg.md](itemD_teacher_scaffold_prereg.md). **Sample record and cut:** [itemD_sample_record.md](itemD_sample_record.md).

**Data handling:** aggregates only. Rewrites, prompts and per-item outcomes stay owner-only in `/tmp/lvr-spongn/programme_s/itemD/`. The measures file is `itemD_measures.json`, sha256 prefix `07069fe1e912cdf2`, from `scripts/itemD_report.py`.

## Result

**Gate G-D: FAIL.** The verified-rewrite yield is **8 / 1,000 = 0.8%** (Wilson 95%: 0.4–1.6%), against a required ≥ 30%. The other criterion, non-trivial lemmas ≥ 50%, holds at 14 / 17 = 82%, but on only 17 lemmas.

As §6 fixes, teacher scaffolds stay out of Programme S stages 2 and 3 and out of M200. No scaling to Euler is proposed. Human stated steps and hindsight cuts remain the sources of T.

**What the pilot shows.** Goedel-Prover-V2-8B, given a human Mathlib proof and asked to restate its intermediate facts as `have` steps, almost never produced a rewrite that both had the requested shape and compiled. This held at one sample, temperature 0.6 and 4,096 new tokens. The main losses come before Lean:
- the output budget ran out;
- or the model did not produce the requested shape.

## 1. Yield and failures (prereg §5.1)

| Outcome | Rewrites | Share |
|---|---:|---:|
| **Verified** | **8** | **0.8%** |
| No code block, generation hit the 4,096-token cap | 264 | 26.4% |
| Fewer than 2 top-level `have` steps | 390 | 39.0% |
| Forbidden tokens (`sorry`, `admit`, `native_decide`, `axiom`) | 89 | 8.9% |
| Statement changed | 79 | 7.9% |
| Empty proof body | 8 | 0.8% |
| Lean error: type mismatch | 22 | 2.2% |
| Lean error: other (unknown identifiers fall here; not split further) | 131 | 13.1% |
| `sorry` warning in the rewrite's span | 9 | 0.9% |
| **Total** | **1,000** | |

**The token budget.**
- **473 of 1,000 generations (47.3%) hit the 4,096-token cap.** The median was 3,627 tokens per generation and the total 3.03M.
- The prompt follows the card's format and asks for a proof plan before the code, so a large part of the budget goes to the plan.
- 264 capped generations never reached a code block.

**Of the 170 rewrites that passed the syntactic gate,** 8 verified (4.7%) and 162 failed in Lean.

## 2. The verified lemmas (§5.2–5.7)

**Shape and length.**

| Measure | Value |
|---|---|
| Lemmas | 17 in 8 rewrites (7 rewrites with 2 `have` steps, 1 with 3) |
| Statement length, median / p90 | 35 / 89 characters |
| Share fitting the 192-character cap as `have h : T` | 100% |

**Triviality (§5.3).** A lemma counts as trivial when it closes by `first \| simp \| omega \| linarith \| norm_num \| decide \| ring \| aesop \| positivity`.
- 3 of 17 lemmas are trivial (17.6%), and 14 (82.4%) are not.
- The mean trivial share per rewrite is 18.8%. No rewrite is all trivial.

**Distinctness (§5.4).**
- 76.5% of lemma statements differ from the theorem's conclusion.
- 88.2% differ from each other.

**Overlap (§5.5–5.6),** on the 8 verified theorems:

| Comparison | Teacher T matching | Recovered |
|---|---:|---:|
| Stage-0 hindsight candidates | 5.9% | 5.6% of 18 candidates |
| The original proof's stated steps | 17.6% | 37.5% of 8 human statements |

**Proof length (§5.7).** The median is 3 top-level steps for both the originals and the rewrites, and the mean change is +0.125 steps.

**With 8 rewrites, the lemma measures describe what the teacher wrote when it succeeded. They do not estimate a population rate.**

## 3. Verification checks

**Grouped full-file check.** It was calibrated before use (§4):
- 0 disagreements with single checks on the 64 smoke theorems;
- self-tests: identity 20 / 20 verify and broken 10 / 10 fail in their region;
- after the attribution fix (deviation 4), grouped equals single on the identity set and on the 64 smoke outputs.

The full run compiled 113 files once each, in about 292 s of compile wall time.

**Errors outside every rewrite span: 2** (one type mismatch, one `declaration uses sorry`). Both are in files with no verified rewrite, so they cannot affect the 8 verified items. They can only make the attribution of a failure less certain.

## 4. Deviations (each recorded before the affected outcome was used)

1. **Cut from 2,000 to 1,000 theorems** under §3's throughput rule. The smoke measured 34.2 s per theorem, which projects about 19 GPU-h for 2,000. The 1,000 are sample indices 0–999 in sampling order. This was recorded in the sample record before full generation, on throughput only.
2. **Top-k 20.** It comes from the pinned `generation_config.json`, together with temperature 0.6 and top-p 0.95. The model card's example states no sampling settings.
3. **Generation attempts.** Two runtime attempts produced no outputs:
   - HF `generate` at batch 32 ran out of GPU memory;
   - HF continuous batching ran out of KV blocks.

   A decode benchmark followed. The run used HF `generate` at batch 16, bf16, SDPA. All attempt GPU time is counted below.
4. **Span attribution (verifier commit `301373c8`).** A rewrite's region now starts at its attached `@[…]` attribute lines and `/-- -/` docstring. This is stricter: a `sorry` warning reported on an attribute line now counts against that item. It was re-tested before the full verification (deviation checks in §3).
5. **Per-file triviality combinator.** In a file that does not import one of the automation tactics, that tactic cannot parse, and one unknown alternative breaks the whole `first | …`. So each file's combinator keeps the prereg order but lists only the tactics available there, found by a per-file probe. Unavailable tactics can only make a lemma look less trivial.

## 5. Cost

| | Used | Cap |
|---|---:|---:|
| **GPU** (gpucoord tickets, L40S) | **10.07 GPU-h**: smoke 0.23, smoke 2 0.92, decode benchmark 0.08, generation 2.91 + 2.98 + 2.95 | 12 GPU-h |
| **CPU, consumed** | **≈ 10.7 core-h** | 30 core-h |

The CPU figure breaks down as:
- generation, about 1 core busy throughout the ≈ 9.9 h of generation tickets: ≈ 10 core-h, estimated because the gpucoord tickets carry no systemd accounting;
- grouped verification, triviality and report, systemd-accounted: 0.15 core-h;
- self-tests and smoke calibration: ≈ 0.3–0.5 core-h, estimated from compile wall time;
- sample construction: 12 core-s.

Rewrites used: 1,000 of the 2,000 cap.

## 6. Reading and limits

**Gate G-D failed on yield.** The design fixed one sample at 4,096 new tokens, so this is a lower bound on what the teacher could do.
- A larger token budget would likely recover part of the 26% that never reached code, and so would a prompt without the proof-plan request or several samples per theorem.
- The 39% that wrote fewer than two `have` steps and the 8% that changed the statement are failures to follow the instruction. More tokens would not obviously fix them.
- The prereg fixed these settings in advance, and this pilot does not tune them.

Any retry would need a new preregistration, and it competes with cheaper sources of T:
- **Hindsight cuts** (stage 0), which are cut from proofs that already verify.
- **Human stated steps.**

Programme S stages 1 and 2 were both NOT SUPPORTED, so there is currently no stage-3 consumer for a third source of T. **Science does not propose a retry.**
