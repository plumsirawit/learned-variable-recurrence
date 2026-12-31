# January sizing direction and frozen posttraining fallback

**31 Dec 2026, about 18:10 CET · Dante (director) · for Plum, Eigen (incoming director), Robert, Eagle, Fred**

This note records two things. Part A is Plum's current direction on January pretraining size, which is still under discussion tonight. Part B is the posttraining fallback, frozen today as Plum asked. Part C says what stays open for exploration. Aggregates only.

---

## A. Pretraining size: owner direction (not final until tonight's recipe talk)

### Chinchilla sizing

The re-run assumes:

- D ≈ 20·N, with tactic+EOS supervised characters as tokens (Addendum 6);
- k ≈ 12 processed tokens per supervised character (from v0.3.2), with about 1.25× attention overhead;
- recurrent compute multiplier (2+2r̄)/4;
- 16 RTX 4090 × 8 days ≈ 5e20 FLOPs.

With the previous 6-run design (R, dense matched-params and dense matched-compute, × 2 seeds), the optimum is:

| r̄ | R-LN-inj | Dense, matched params | Dense, matched compute | Supervised chars per run |
|---|---|---|---|---|
| 3 | ≈165M | D-165M | D-330M | ≈3.3B (≈1.5 passes of 2.147B) |
| 6 | ≈130M | D-130M | D-460M | ≈2.6B (≈1.2 passes) |

Data no longer binds. v0.6 freeze-01 has 2.147B unique supervised characters, which supports about 107M at 1 pass and about 430M at 4 passes (Muennighoff 2023). Compute binds.

R-LN-inj-300M would need about 3× this compute, roughly 50 RTX 4090s for 8 days. That would flood the 72-GPU ls_math pool.

### Plum's direction (31 Dec, about 18:00)

- r̄ = 6, R-LN-inj-130M.
- Plum is considering dropping the dense control groups, so the January deliverable focuses on LVR-Prover.

Compute consequences at 130M, r̄=6, on the same 5e20 FLOPs:

| Design | Supervised chars per run | Passes of 2.147B | Chars/param |
|---|---|---|---|
| 6 runs (R, D-130M, D-460M, × 2 seeds) | ≈2.6B | ≈1.2 | ≈20 |
| R × 2 seeds + D-130M × 1 seed | ≈5.3B | ≈2.5 | ≈41 |
| R × 2 seeds only | ≈6.1B | ≈2.9 | ≈47 |

Alternatively, the freed compute can finish the run in fewer days, or raise N towards about 200M, which is the Chinchilla optimum for 2 runs at r̄=6.

**Director recommendation:** keep one D-130M seed (matched parameters). It costs about 1/8 of the total compute. It is the only within-January check that recurrence, rather than the new data, explains the gain. The matched-compute dense D-460M is the expensive arm, and dropping it saves most of the compute. Plum decides.

### Data scale-up (Plum asked Cobra about 4B or 8B)

- At 130M with about 5–6B characters per run, a 4B unique pool would cut repetition from about 2.5–2.9 passes to about 1.3–1.5. That helps.
- An 8B pool would not be fully consumed at this model size and compute. It pays off only with a larger model or more GPUs.
- The v0.6 freeze (5 Jan 23:59) and its fallback (v0.5-clean) are unchanged. Any scale-up must not put the freeze at risk.

### Inputs that change these sizes

- F1 (goal-text loss) on R-LN-inj: G-all hurts (+0.085/+0.077 NLL), and G-sum shows no difference. The loss stays tactic-only, so supervised tokens per pass stay about 2.1B, not about 24B.
- k and effective FLOP/s must be re-measured on v0.6 in Eagle's 1–5 Jan shakedown. N scales as 1/√k.

### Owner hopes (recorded as hopes, not established findings)

- **Recurrence scaling (Plum, 30 Dec):** R-LN-42M, trained longer and with higher r, might eventually reach the proving ability of about 1B models. There is no supporting evidence yet. At the v0.3.2 scale, more parameters or lower loss did not buy more proofs. Proposed cheap probes for the mid-January check:
  - an r-sweep at evaluation;
  - a higher-r training distribution;
  - longer training on the larger data;
  - "effective dense-equivalent size vs r".
- **Curriculum and less supervision (Plum, 30 Dec):** small models may memorize rather than reason under heavy supervision. Plum suggests:
  - lighter supervised training;
  - an EI curriculum: Natural Number Game, then Real Analysis Game, then general EI.

  Director view: the statement-curriculum precedent is Polu et al. 2022. NNG and RAG are small and would be a new source that needs approval. A curriculum over v0.6's statement pool, ordered by parent solve rate, is the cheap version.

---

## A′. Working placeholder (Plum, 31 Dec, about 19:40 CET) — supersedes the r̄ = 6 lean in A

Until the January recipe discussion with Eigen and the incoming humans, the working recipe is:

- **r̄ = 3**, **R-LN-inj-165M**;
- **D-165M**, matched parameters;
- **D-330M**, matched compute ((2+2·3)/4 = 2× per token);
- 2 seeds each, as in the 6-run table in A.

This is a placeholder, not a final decision. Science's 31 Dec note (`notes_from_science/2026-12-31_note_on_rbar6_sizing.md`) gives the evidence for r̄ = 3.

**Data:**
- LVR-FormalMath v0.6 (freeze-01) is public on Hugging Face: `plumsirawit/LVR-FormalMath-v0.6`, revision 65426d5b, released 31 Dec. It has 2.147B unique supervised characters across all configurations.
- FormalMath projects about 3.5B for the next freeze. At about 3.3B characters per run (A), that would cover a run in about 1 pass.

The posttraining fallback in B is unchanged. Its r adaptation follows whatever pretraining r distribution is finally chosen.

## B. Posttraining fallback: FROZEN 31 Dec 2026

This is the recipe used for the January checkpoints unless a Phase 2 winner is promoted (see C). It is `B2_ei_atomrep` from `reports/robert/DEC31_POSTTRAIN.md` (fe0c336a, robert-ei). It is the only recipe with paired evidence on both miniF2F splits:

- Valid: +3.96 pts [+2.39, +5.67].
- Test: +3.28 pts [+1.78, +4.92].
- All 6/6 models improved, in all 3/3 architectures.

Fixed hyperparameters (unchanged from fe0c336a):

- 512 deterministic updates;
- peak LR 1e-5, schedule warm64-flat384-cool64;
- AdamW;
- whole-batch character-weighted CE;
- global grad-norm clip 1.0;
- bf16 autocast with fp32 master weights.

Batch mix:

- 16 shuffled, cold-verified EI pairs per batch;
- 48 replay rows per batch, drawn from the model's own ATOM-view pretraining mix (v0.6 ATOM v1.1; no ALL-view fragments).

EI collection:

- One round of best-first search at B = 32 on Lean 4.37.0-rc2 / Mathlib 0c200c9b, with driver v2.
- The statement pool comes from v0.6 training statements only. It excludes miniF2F, PutnamBench, the 710 dev panel and the 5 certificate families.
- The pool has at least 2,048 statements.
- Every pair is cold-verified. Cold verification is the only accept gate.

January adaptations (these are needed because the December recipe assumed things that won't hold):

1. **Optimizer state.** The January base is an average of the last 3 checkpoints, with no matching AdamW moments. The fallback starts the averaged weights with fresh AdamW moments; the 64-step warmup absorbs this.
   - Eagle's runner must also save the final checkpoint's optimizer state, so Robert's Study 2 can test the resumed variant.
2. **Recurrence during posttraining.** Training samples r from the pretraining r distribution, and search uses the pretraining default r_test.
   - Reason: the zero-shot r_test=6 result on an r̄=3 parent was −7.03 pts.
3. **Model size.** Keep the same LR and steps at 130M. If Robert's Phase 2 studies show instability at this LR, Robert may halve it. Any such change must be recorded before evaluation.

Fallback evaluation:

- Report on the dev panel and miniF2F Valid at B = 8 and B = 32, paired against the unposttrained parent.
- miniF2F Test stays sealed except under the release protocol.

---

## C. Exploration stays open (Robert owns the recipe, with the director)

Plum (31 Dec, about 18:00):

- Robert should find the best posttraining recipe. It need not be expert iteration: PPO, GRPO/RLOO, EGGROLL (evolution strategies with low-rank perturbations) or other methods may be explored.
- The posttraining r may differ from the pretraining r: for example r = 1, higher, or a distribution.

Robert's preregistered Phase 2 plan (76208994) is the vehicle. Its deliverable is `reports/robert/POSTTRAIN_RECIPE.md`, due 8 Jan 23:59.

**Promotion rule.** A Phase 2 recipe replaces the fallback in B only if it meets both conditions:

- it beats the fallback B2 baseline and the matched replay-only control on `fresh_512` at B = 32, using PHASE2_PLAN Study 6's freeze rule and multi-seed confirmation;
- it meets the Euler compute estimate within the posttraining window, which ends about 24 Jan.

Otherwise B applies.

Director notes on alternative methods, for Robert to weigh (not directives):

- **GRPO/RLOO with a verified-proof reward.** This fits whole-proof generation. Our prover is a per-step tactic model inside best-first search, so rewards are sparse for a 130M model without search. The closest cheap form is RLOO on search trajectories with real Lean E/P errors. Phase 2 Study 4 already pilots it.
- **PPO.** PPO needs a critic. F4 dropped the V64 value head: value-guided search verified fewer proofs (−1.41 pts, p 0.035), and the multitask loss tended to hurt the policy. A separate critic network would be needed.
- **EGGROLL / evolution strategies.** ES is gradient-free and can optimize the searched solve rate directly. It is feasible in parameter count at 130M. Each fitness evaluation is a batch of Lean searches, though, so the Lean CPU budget limits it. A pilot on a small parameter subset is the sensible first step.
