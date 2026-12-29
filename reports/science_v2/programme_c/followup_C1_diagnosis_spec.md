# C1 fine-tune drop: diagnosis spec D0–D3 (frozen before any score)

29 December 2026 · Science (swart).

**Authority:** director note `2026-12-29_c1_diagnosis_d0_d3.md` (`093d7b06`), owner approval "Yes, go ahead with D0–D3". D4 is not authorized.

**Roles:** Prover-Euler executes on Euler. Science analyses and reports on main.

**Caps:** ≤ 30 CPU core-h of tracing and ≤ 3 GPU-h of scoring, inside the C1 remainder. Stop and report if a projection exceeds either.

**Data rules:**
- The post-pin slice is evaluation-only. It never becomes training data and is never published.
- Per-pair and per-item records stay private on Euler. Only aggregates go to git.
- miniF2F, PutnamBench and the 710 development panel are excluded from every step, except D1's existing counts.

**Checkpoints, 20 in all:** for each of the 4 C1 parents (D8-42M s1/s2, R-LN-21M s1/s2), score the pretrained parent, control r1, control r2, student r1 and student r2. Every score logs the checkpoint hash.

## D0 · audit (no compute)

**Report per parent:**
1. The learning rate at the last pass-4 step, against C1's constant 3e-5.
2. Whether the AdamW moments and step count were resumed from the pass-4 state.
3. Weight decay and clipping in pass 4 and in C1.
4. Mean replay-stream training loss over the first and the last 200 updates of each control round, against the parent's mean pass-4 loss over its last 2,000 updates. This uses the same loss definition, from the logs.

**Readings:**
- **Re-heat:** if the pass-4 final lr is below 1.5e-5 (half of 3e-5), C1's constant lr is a re-heat.
- **Continued memorization:** if the control's last-200 replay loss falls below the parent's pass-4 loss by more than 2% relative.
- Both, one or neither can hold. D0 is read together with D2.

## D1 · control against parent (no compute)

**Report:** aggregate (b, c) per parent and pooled for control r2 against the parent on the existing private miniF2F Valid seed-41 records (b = control-only, c = parent-only). Control r1 is secondary.

**Test:** exact two-sided McNemar on the pooled counts.

**Reading:** this puts the control drop (−22 pooled) on the same paired footing as the student drop (33 vs 50, p ≈ 0.078). It is descriptive. Nothing is selected on it.

## D2 · loss on unseen Lean data

**Revision:** Mathlib `e06742a856ec7fa2ad4378f30e32e500e9015b08` (master, 15 December 2026).
- It is the last first-parent commit before the bump to v4.37.0, so it uses **the same toolchain `leanprover/lean4:v4.37.0-rc2`** as the training pin `0c200c9b`. The same REPL and trace code apply.
- It is 287 first-parent commits after the pin, which is an ancestor.
- Between the two, 4,920 files under `Mathlib/` changed.
- Do not substitute another revision. If e06742a cannot be traced within the cap, stop and report.

**Declaration selection (applied in order):**
1. Take the `theorem`, `lemma` and `instance` declarations at e06742a that are proved by a tactic block (`by …`).
2. Keep those whose fully qualified name is **absent at the pin**. Resolve `_root_.` and namespaces to the compiled name.
3. Drop moves and renames: remove any declaration whose statement text (signature up to `:=`, whitespace-normalized, name removed) occurs at the pin.
4. Drop `@[deprecated]` aliases and auto-generated declarations.
5. Trace the surviving declarations with the existing trace code and the training rendering: ppGoal at width 120, the 1,200-character window and the 435-row encoder, giving (goal, tactic) pairs.
6. **Dedupe against training:** drop every pair whose (rendered goal, tactic) is identical to a v0.3.2 training pair occurrence. Report how many were dropped.

**Sample:**
- If more than 20,000 pairs remain, draw 20,000 uniformly without replacement with seed `20261229`, after sorting by (file, decl_line, step).
- If fewer remain, use all of them and report the count.
- Report the number of pairs, declarations and files.

**Tracing cost guard:**
- Trace a seeded pilot of 20 files (seed 20261229) first.
- If the projection over all files that contain selected declarations exceeds 30 core-h, keep a seeded file subsample that fits. Files are drawn in seeded order. Report the subsampling.

**In-sample reference (D2-ref, same scoring cost):**
- 20,000 pairs drawn with seed `20261229` from the v0.3.2 training pairs of the historical **train** partition, one draw per pair occurrence.
- This separates "unseen loss rises while in-sample loss falls", which is the memorization signature, from a uniform shift.

**Metric:**
- Teacher-forced mean NLL per tactic token, in nats, over all pairs, scored identically for the 20 checkpoints.
- Contrasts are paired on identical pairs.

**Primary contrast:** Δ_ctrl = control r2 − parent on the post-pin slice.

**Secondary contrasts:**
- control r1 − parent;
- student r1 − parent and student r2 − parent;
- student r2 − control r2;
- each of these on D2-ref.

**Interval:** a 90% interval from a cluster bootstrap over declarations (2,000 resamples), per parent and pooled over the 4 parents with equal weight.

**Readings:**

| outcome on post-pin | condition | implies |
|---|---|---|
| **rises** | pooled Δ_ctrl > 0, its 90% interval excludes 0, and Δ_ctrl > 0 in ≥ 3 of 4 parents | Continued training on the C1 schedule degrades the policy on unseen Lean. The drop is a generalization effect of the base update. C1b's lr and update count must be chosen to keep post-pin NLL at or below the parent's. |
| **memorization signature** | "rises" holds and D2-ref Δ_ctrl < 0 with its interval excluding 0 | As above, plus overfitting to the replay data. It favours fewer updates or more data over a pure lr change. |
| **flat** | the pooled 90% interval lies within ±0.01 nats per token | The policy's unseen-data likelihood is unchanged, so the drop is not an NLL effect. Look at D3 (search-time sampling). |
| **falls** | pooled Δ_ctrl < 0 with the interval excluding 0 | The miniF2F drop is not a generalization loss on Mathlib-style data. Suspect search-time effects (D3) or a miniF2F-specific shift. Report it, with no recipe implication beyond D3. |
| **otherwise** | — | Inconclusive at this size. Report it as such. |

## D3 · sampling sharpness

**State sets:**
- **D3-train (primary):** 2,000 goal states drawn with seed `20261229` from the historical train partition, at most one state per declaration, in the training rendering.
- **D3-post (secondary):** 2,000 states drawn with the same seed from the D2 post-pin slice, one per declaration.

**Decoding:** the C1 search decoder unchanged, with k = 8 samples per state, the same temperature and maximum length as C1 search, and sample seed 41.

**Metrics:**
1. **First-token entropy:** the exact entropy of the next-token distribution at the first tactic token, over the full vocabulary.
2. **Entropy rate:** the mean per-token NLL of each checkpoint's own k = 8 samples. This is a Monte-Carlo estimate of the sequence entropy rate.
3. **Distinct share:** the share of the 8 samples that are distinct after whitespace normalization.
4. **Parse share:** the share that parse as a Lean 4 tactic sequence at the pin. Parse only, with no elaboration, using the existing parse check.

**Contrast and interval:** paired checkpoint − parent, with a 90% bootstrap over states.

**Readings:**

| outcome | condition | implies |
|---|---|---|
| **sharper** | control r2 lowers both the entropy rate and the distinct share against the parent, intervals excluding 0, in ≥ 3 of 4 parents | Fewer distinct candidates at fixed k = 8 and temperature 1 would explain fewer search solves without needing an NLL change. Later search comparisons must keep the decoder matched, and C1b may consider temperature or k as declared, prereg-fixed settings. |
| **parse drop** | the parse share falls by ≥ 2 points with the interval excluding 0 | Syntax degradation. Check the tokenizer or window handling in the C1 training input before C1b. |
| **unchanged** | neither of the above | Sampling diversity does not explain the drop. |

## Order, combination and decision use

- **Order:**
  - Prover-Euler may run D0, D1 and D3-train before this spec lands.
  - D2, D2-ref and D3-post use the slice defined here and are scored only after this commit.
- **Report:** Science writes one aggregate report covering D0–D3.
- **Combined readings:**
  - D0 re-heat with D2 rises: the schedule is the cause.
  - D0 memorization with the D2 memorization signature: over-training on replay is the cause.
  - D2 flat with D3 sharper: decoding is the cause.
  - Anything else: reported as mixed.
- **Decision use:** no recipe changes on these results without a new preregistration. C1b (director `592309be`) is preregistered after D0 and D2 report. Its lr and update count are chosen on D2's post-pin NLL, never on miniF2F.

## Amendment 1 (2026-12-29 13:52 CET, before any D2 or D3 score; after Euler check-in 24, `1f42fed2`)

**A1 · Rendering parity (required before any D2 score).**

Euler reports that its tracer, `scripts/trace_mathlib.py`, takes goals from the REPL's `allTactics` pretty-printing. The v0.3.2 rows were rendered by `Meta.ppGoal` at width 120 in the training driver. A rendering mismatch would shift NLL for every checkpoint, independently of generalization. So, before D2:
1. Trace 2 pre-pin files at `0c200c9b` with the D2 pipeline. The files are drawn with seed 20261229 from historical-train files that hold ≥ 20 v0.3.2 rows.
2. Compare the rendered goal string, after the 1,200-character window, with the v0.3.2 row for the same (declaration, tactic step).
3. **Criterion:** ≥ 99% exact identity, and the same tactic strings.
4. If it falls short, switch D2 to the driver's `ppGoal` rendering (or fix the tracer) and repeat.
5. Report the identity rate. All of this is inside the 30 core-h tracing cap.

D2-ref uses the stored v0.3.2 rows directly, so it needs no parity step.

**A2 · D0 windows.** The parent fit logs hold only single-batch losses every 500 steps, so the windows in §D0 (control last 200 updates against parent last 2,000) cannot be formed exactly. Science accepts Euler's windows instead: the parent's logged losses over the second half of pass 4, against the mean of the control's logged 100-step means. The ≥ 2% relative threshold and the reading are unchanged.

**Recorded from check-in 24** (D0 and D1 need no slice). Science checked these, but they are not yet reported. The C1 diagnosis report will carry them, together with D2 and D3.

**D0:**
- The pass-4 final lr is 3e-5 for all 4 parents, which is the cosine floor. It is above 1.5e-5, so **no re-heat**.
- Control r2 replay loss against the parent's late pass-4 level, relative: −21%, −29%, −2.7% and −16%. All 4 are beyond −2%, so this **meets the memorization reading**.

**D1:**

| pooled b / c against the parent | two-sided exact McNemar |
|---|---|
| control r1: 39 / 50 | p = 0.29 |
| **control r2: 29 / 51** | **p = 0.018** |
| student r1: 37 / 45 | p = 0.44 |
| student r2: 33 / 50 | p = 0.078 |

Per parent and pooled, these reproduce the recorded cells. For example, control r2 = 174 − 51 + 29 = 152.
