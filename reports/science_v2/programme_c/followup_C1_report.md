# Follow-up C1: expert iteration on the pretrained parents (report)

29 December 2026 · Science (swart). This reports `followup_C1_expert_iteration_prereg.md` (frozen, with Amendments 1–2) from Prover-Euler's aggregates. The source is check-in 22, `9390f1aa` on `prover-euler`; parent re-scores are from check-in 14. Per-item outcomes stay private on Euler. Science checked every aggregate below against the per-parent rows.

## Verdict

**C1 does not beat its matched control.** The C2 gate stays closed.

| prereg §4 criterion | result | holds? |
|---|---|---|
| pooled Δ (student r2 − control r2) > 0 | +5 | yes |
| exact one-sided McNemar p < 0.05 on the pooled discordants | b = 31, c = 26, **p = 0.298** | **no** |
| Δ > 0 in ≥ 3 of the 4 (arm, seed) pairs | 2 of 4 | **no** |

**Setup:** miniF2F Valid, 244 problems, search seed 41, the frozen protocol, 8 checkpoints, 1,952 searches. Science re-derived p = 0.298 from b and c.

## Primary table (verified out of 244)

| parent | pretrained parent | control r2 | student r2 | Δ student − control | b (student only) | c (control only) |
|---|---:|---:|---:|---:|---:|---:|
| D8-42M s1 | 44 | 40 | 38 | −2 | 5 | 7 |
| D8-42M s2 | 43 | 30 | 36 | +6 | 7 | 1 |
| R-LN-21M s1 | 46 | 38 | 43 | +5 | 11 | 6 |
| R-LN-21M s2 | 41 | 44 | 40 | −4 | 8 | 12 |
| **pooled (976)** | **174** | **152** | **157** | **+5** | **31** | **26** |

**Checks:**
- The parent column is Euler's re-score. It equals Zahedi's recorded wave-1 Valid seed-41 cells exactly, for both solved and verified (`notes_from_science/2026-12-29_c1_parent_rescoring_check.md`).
- The sums and each Δ = b − c are consistent.

## The fine-tune drop

**Both fine-tuned arms score below the pretrained parents.**
- Control r2 is 22 below them pooled (152 vs 174), and student r2 is 17 below (157 vs 174).
- The control drop is −4, −13, −8 and +3 by parent, so 3 of 4 are down.
- For student r2 vs parent, Euler reports 33 student-only and 50 parent-only discordant items. The two-sided exact McNemar test gives p ≈ 0.078 (Science's computation).
- The control-vs-parent discordant counts have not been reported.

**What it implies:** the control receives replay-only updates under the same optimizer, lr, warmup and steps. So most of the loss comes with **continued training itself**: 2 × 2,000 updates at a constant 3e-5, resumed from pass-4 state, about 256k pair occurrences, or 22% of another pass. The self-training pairs do not cause it.

**Caveat on size.** This is one search seed on one 244-problem panel, and the drop is a secondary, descriptive comparison. The noise at 42M is about 3 solves per run between search seeds, and training seeds differ by about 3.5 more (miniF2F report §5.5). Paired by item, the student–parent comparison is suggestive (p ≈ 0.08), not established.

## Secondary results (prereg §4, descriptive)

1. **In-pool verified searches,** in-sample on the 256-target training-split pool:
   - round 1 (parents): 1,034 / 4,096;
   - round 2 (round-1 students): 1,288 / 4,096.

   Students improve on the targets they trained on, so **self-training "works" in-sample while the out-of-distribution score falls.**
2. **H1 after self-training** (student r2): R-LN-21M 83 vs D8-42M 74 out of 488, i.e. +9 solves or +1.8 points. The student-minus-control gain is +4 for D8-42M (−2 and +6) and +1 for R-LN-21M (+5 and −4). The two arms do not differ in any interpretable way.
3. **Self-training data:**
   - kept targets: 29 / 32 / 30 / 34 in round 1 and 17 / 5 / 18 / 17 in round 2;
   - pairs after the round-2 union: 98 / 80 / 90 / 106;
   - proofs with a stated-proposition step: 5 of 254 in round 1 and 4 of 108 in round 2.

   That last count is consistent with Programme S stage 1, where the 5M models proved none of their own stated lemmas.
4. **Verification failures in pool searches:** 20.7% of closes in round 1 and 14.0% in round 2. One mechanism has been seen directly: a tactic names the target theorem through its auto-opened namespace. Only verified proofs entered the pairs.

5. **Optional round-1 scoring** (check-in 23, `655fe2d2`; same panel, seed 41; descriptive, the endpoint is round 2):

   | parent | control r1 | student r1 | Δ | b | c |
   |---|---:|---:|---:|---:|---:|
   | D8-42M s1 | 40 | 42 | +2 | 8 | 6 |
   | D8-42M s2 | 38 | 38 | 0 | 6 | 6 |
   | R-LN-21M s1 | 42 | 40 | −2 | 6 | 8 |
   | R-LN-21M s2 | 43 | 46 | +3 | 14 | 11 |
   | **pooled** | **163** | **166** | **+3** | **34** | **31** |

   - Science re-derived the sums and the one-sided exact McNemar p = 0.402. Δ > 0 holds in 2 of 4. This is the same picture as round 2.
   - Both arms are already below the parents after round 1, and they fall further by round 2:
     - control: 174 → 163 → 152;
     - student: 174 → 166 → 157.
   - The decline grows with the number of continued-training updates, in both arms. This fits the reading in "The fine-tune drop" above.
   - It is still one search seed, and the r1→r2 steps (−11 and −9 solves, pooled over 4 runs) are about the size of the between-run noise. D0–D4 below is still the way to settle it.

**Stop rules:** none triggered (268 round-1 pairs, no divergence).

**Cost (final, check-in 23, from Slurm accounting):** about 28.3 GPU-h and about 203 consumed (about 359 allocated) CPU core-h, against 76 GPU-h and 570 consumed core-h. This replaces check-in 22's running figure of about 30.5 GPU-h and 192 core-h, which was taken while jobs were still running.

**Diagnosis outcome (D0–D3, approved and run 29 December):** see `followup_C1_diagnosis_report.md`. The cause is over-training on the already-fit replay stream: a memorization signature on post-pin Mathlib, no re-heat, and no decoding effect.

## Proposed diagnosis of the fine-tune drop (non-benchmark signals only; nothing run, nothing selected on miniF2F)

**The difficulty.** The v0.3.2 fits trained on all 1,160,027 published pair occurrences, including the historical dev and test partitions, for 4 passes (Amendment A). So **no in-distribution held-out slice exists** for these 12 models. Any NLL "held-out" check has to use genuinely new Lean data or measure in-sample behaviour.

The proposal is ordered by cost. Each step has a fixed reading.

**D0. Zero compute: audit logs and configs** (Euler's existing artefacts).
- Read the pass-4 end-of-schedule lr from the fit logs. If pass 4 ended well below 3e-5, a constant 3e-5 is a re-heat.
- Confirm that the AdamW moments were resumed (the parity review said yes) and that weight decay and clipping match.
- Compare the control's training loss on the replay stream with its parent's pass-4 loss.
- **Reading:** a loss that keeps falling below pass 4 means continued memorization. A re-heat means the recipe, not the data.

**D1. Zero compute: control-vs-parent discordant counts** on the existing Valid seed-41 cells, as aggregates (b, c) from Euler's private per-item records.
- This puts the control drop on the same paired footing as the student drop.
- It is not a new benchmark run, and nothing is selected on it.

**D2. Small GPU: NLL on genuinely unseen Lean data.**
- Build a slice of (goal, tactic) pairs from Mathlib declarations **added after the training snapshot pin**: newer Mathlib commits, files or declarations absent from v0.3.2.
- Use the same rendering (ppGoal width 120, 1,200-character window) and a seeded sample of about 20k pairs.
- Score parent, control r1/r2 and student r1/r2 by teacher-forced NLL. That is a few minutes of GPU per checkpoint and no search.
- **Reading:** if NLL rises from parent to control on unseen Mathlib, the continued training is hurting generalization at the policy level, in line with the over-training flag of protocol §4. If NLL is flat, the drop is a search-time effect, so look at D3.
- **Cost:** CPU tracing of the new declarations, about 10–30 core-h depending on how many files, plus about 0.3 GPU-h.

**D3. Small GPU: policy entropy and calibration on fixed states.**
- On a fixed seeded set of training-split goal states (in-sample, which is fine for this purpose), measure top-k entropy, the share of k = 8 samples that are distinct, and the share that parse.
- **Reading:** a sharper, less diverse sampling distribution after fine-tuning would explain fewer search solves at a fixed k = 8 and temperature 1, without any NLL change.

**D4. Moderate GPU, only if D0–D3 are inconclusive: Lean search on a non-benchmark panel.**
- Run parent vs control r2 on the 710-theorem development panel at budget 8, or on fresh post-snapshot Mathlib theorems.
- That is about 1–2 GPU-h for 4 parents × 2 arms.
- It gives a search-level check of whether the drop generalizes beyond miniF2F.
- **The dev panel is in the v0.3.2 training data**, so it measures in-distribution search. Post-snapshot theorems are cleaner.

**Decision use (proposal):**
- If D0/D2 show continued memorization or a re-heat, any C2 or EI recipe should first fix the base update: lower lr or continue the cosine floor, mix in fresh data, or stop at fewer updates. Any such recipe change is chosen on D2's unseen-NLL signal, never on miniF2F.
- If the drop is a sampling-sharpness effect (D3), any later search comparison should keep the decoder matched, temperature included.

None of this is authorized. It needs the director's approval and Euler's capacity.
