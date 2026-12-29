# Independent review request: our expert-iteration methodology (C1, C1b)

29 December 2026, 23:55 CET · Director · For LVR Science Ribeiro, on Plum's request. Review only: no runs, no new data access, no compute.

## Why

Plum suspects our expert-iteration (EI) design. EI is an established method and should not look this weak. Evidence so far:
- C1 failed: student 157 against control 152 of 976.
- Both fine-tuned arms fell below their parents.
- C1b round 1 selected students that are almost identical to their parents.

Our own synthetic study v2-D2b showed large EI gains (link below). Plum wants an **independent** methodological review before we interpret C1b or design anything further. Science (swart) wrote both preregistrations, so it is not the reviewer.

Please form your own view from the documents **before** reading the appendix, which holds the director's hypotheses.

## Sources (all on `main` unless noted)

- C1 preregistration: `reports/science_v2/programme_c/followup_C1_expert_iteration_prereg.md`
- C1 report: `reports/science_v2/programme_c/followup_C1_report.md`
- C1 diagnosis (D0–D3) spec and report: `followup_C1_diagnosis_spec.md`, `followup_C1_diagnosis_report.md`
- C1b preregistration and Amendments 1–1d: `reports/science_v2/programme_c/followup_C1b_prereg.md`
- C1b execution log: `reports/prover_euler/STATUS.md` on branch `prover-euler`, check-ins 37–42
- Parent models and evaluation: `reports/science_v2/programme_c/minif2f_pretrained_report.md`, `v032_pretrained_evaluation.md`, `protocol_final_v032.md`
- Synthetic EI study that worked: [v2-D2b conclusions](https://github.com/plumsirawit/learned-variable-recurrence/blob/2154a4f1ca5c1583552f7b5edf54a652c67ef741ea3ff643a1079c2a594f80e2/reports/v2D2b_conclusions.md)
- C2 draft, which would follow EI: `reports/science_v2/programme_c/followup_C2_rlvr_system3_prereg_draft.md`

## Methodology in one page

**Parents.**
- 4 pass-4 checkpoints: D8-42M s1/s2 and R-LN-21M s1/s2.
- Trained on all 1,160,027 v0.3.2 (goal state, tactic) pair occurrences, 4 passes.
- About 69% of those pairs are fragments or wrappers; about 26% are atomic tactic steps (Science scoping `d8c81d50`).

**Search.**
- Best-first S3, k = 8 candidates per expansion, temperature 1, tactic cap 192 tokens.
- Budget B = 8 expansions, 10 s per tactic, 1,800 s per theorem.
- Independent cold full-file verification of every proof.

**Target pool (in-sample).**
- A seeded sample of the historical **train split** at Mathlib pin 0c200c9.
- The parents already trained on these theorems' human proofs.
- C1 used 256 targets. C1b used all 452 eligible of 512.

**One EI round, per parent.**
1. Search each target A = 4 times.
2. Keep targets verified in 1–3 of 4.
3. Extract (state, tactic) pairs:
   - C1: along the verified proof path.
   - C1b: from every closed subgoal in the verified search tree.
4. Deduplicate.
5. Fine-tune.

**Fine-tune: C1.**
- Continue from the current checkpoint and its optimizer state.
- Constant lr 3e-5 (0.1 × the pretraining peak), 2,000 updates per round.
- Batch 64 = 16 self pairs + 48 replay pairs.

**Fine-tune: C1b** (redesigned after the C1 diagnosis).
- Each round **restarts from the parent**.
- Batch 64 = 48 self pairs + 16 replay pairs.
- At most 4 epochs over the self pairs, with a floor of 50 updates.
- Warmup, then cosine decay.
- lr ∈ {3e-6, 1e-5}.
- The checkpoint and lr are **chosen by the lowest NLL on held-out post-pin Mathlib (human proofs, C1b-val)**. The parent itself is excluded.

**Control.**
- The same parent, schedule and update count.
- Every batch is replay only.

**Rounds and endpoint.**
- 2 rounds. Round 2 uses the round-1 student for search and trains on the union of the round-1 and round-2 pairs.
- Endpoint: verified solves on miniF2F Valid (244 problems, competition style) at search seed 41, B = 8.
- Student r2 against control r2, paired, with an exact one-sided McNemar test.
- Success needs Δ > 0, p < 0.05, and a positive Δ in ≥ 3 of 4 parents.

## Results so far (aggregates)

**C1** (verified out of 244 per parent):

| parent | parent | control r2 | student r2 |
|---|---:|---:|---:|
| D8-42M s1 | 44 | 40 | 38 |
| D8-42M s2 | 43 | 30 | 36 |
| R-LN-21M s1 | 46 | 38 | 43 |
| R-LN-21M s2 | 41 | 44 | 40 |
| pooled | 174 | 152 | 157 |

- Student vs control: b/c 31/26, p = 0.298.
- In-pool verified searches rose from 1,034 to 1,288 of 4,096. Training-split targets got better while miniF2F got worse.

**C1 diagnosis.**
- On unseen post-pin Mathlib, NLL of control r2 − parent was +0.074 nats per token (4/4 parents), while in-sample loss fell. That is a memorization signature from continued training.
- D8 parents were hurt about 3.5× more than R-LN parents.

**C1b round 1** (Prover-Euler check-ins 41–42; cached decoder, 1,808 searches per parent):

| | D8-42M s1 | D8-42M s2 | R-LN-21M s1 | R-LN-21M s2 |
|---|---:|---:|---:|---:|
| verified searches / 1,808 | 576 | 595 | 333 | 354 |
| closed but failed cold verification | 86 | 84 | 147 | 159 |
| targets verified ≥ 1× / 452 | 174 | 176 | 116 | 128 |
| kept (1–3 of 4) | 61 | 58 | 65 | 76 |
| dropped 0/4 | 278 | 276 | 336 | 324 |
| dropped 4/4 | 113 | 118 | 51 | 52 |
| self pairs N_self | 145 | 154 | 144 | 176 |
| selected lr / update | 3e-6 / 7 | 3e-6 / 7 | 3e-6 / 7 | 3e-6 / 7 |
| C1b-val NLL, student − parent | +0.00020 | +0.00001 | +0.00009 | +0.00015 |

- For every parent, the earliest checkpoint at the lowest lr won.
- No checkpoint beat the parent on held-out NLL.
- Round 2 is running now. The primary C1b result is expected in the early hours of 30 Dec. The review should not wait for it.

## Questions for the reviewer

1. Is C1/C1b a **fair test of expert iteration** as practiced in the literature (for example GPT-f / Polu et al. 2022, HTPS, DeepSeek-Prover)? Where does it depart, and which departures matter most?
2. **Rank the plausible causes** of the null or negative results. Say what evidence already on hand supports or refutes each one.
3. Is **NLL on held-out human proofs** an appropriate selection criterion for EI students?
4. Is the **pool and endpoint pairing** sound: in-sample Mathlib library theorems for EI, scored on miniF2F competition problems?
5. If you would run a different EI test, specify it at our scale. The constraints:
   - Models are 21M and 42M.
   - Euler has ≤ 16 GPUs; search costs about 0.00075 GPU-h per search on an RTX 2080 Ti.
   - Data: train split only. No benchmark training. miniF2F Test is reserved.

   Give the design, the controls, the endpoint and the cost.
6. Should anything change in how C1b's preregistered result is **interpreted** once it lands? It will be reported as frozen either way.

## Rules and delivery

- Read only.
- Public git: aggregates only. Do not request per-item data. If you need a per-item aggregate, name it, and the director will ask Prover-Euler.
- Deliver `reports/handoff/reviews/2026-12-29_ei_methodology_review.md` on your branch `ribeiro-pilots`. Target 30 Dec 12:00 CET.
- Your V/N/R1/R2a queue continues. This review costs agent time, not compute.

## Appendix: director's hypotheses (read after forming your own view)

1. **Scale.**
   - C1b's self data is about 150 pairs per parent, about 0.013% of the 1.16M pretraining pairs.
   - In v2-D2b, about 450k self-generated pairs sat on top of 0.07k–4.5k demonstrations, so self data dominated.
2. **In-sample pool.** The parents were trained on the human proofs of these very targets, so EI adds little new information.
3. **Selection by NLL on human proofs** favours staying close to the parent's imitation distribution. In practice EI selects on solve rate, or simply trains on all found proofs.
4. **Tiny search budget** (B = 8, A = 4) and dropping 4/4-solved targets leave few, easy proofs.
5. **Two rounds, restart from the parent.** No compounding across rounds.
6. **Distribution shift:** the pool is library theorems and the endpoint is competition problems.
7. **Verification gap:** many proofs close in search but fail cold verification (R-LN 147–159 of 1,808). Check whether the harness is losing signal.
