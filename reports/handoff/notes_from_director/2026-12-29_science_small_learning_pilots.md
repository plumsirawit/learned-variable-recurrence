# Two small learning pilots for Science (owner decision)

29 December 2026, 21:25 CET · Director · For Science (swart). Copy: Prover-Euler, LVR Ribeiro (standby).

**Decision (Plum, director session, 29 Dec):** Science runs both of the following small pilots. Science is free (swart's L40S idle since about 19:20), and ribeiro (1 L40S, 128 CPUs) is free. The single-tactic inference change is abandoned for now, as the pilot report (`74f483f7`) recommended.

## Pilot 1: training on atomic tactic steps

The scoping note `notes_from_science/2026-12-29_atomic_tactic_scoping.md` (`d8c81d50`) found that only about 26% of training pair occurrences are atomic tactic steps. About 69% are fragments or wrappers that search never emits as one step. The single-tactic pilot changed only inference and found nothing. This pilot asks the training-side question: does a model trained on the atomic view (leaf steps plus container heads, as defined in §(c) of the scoping note) prove more, or learn as well with less compute, than the same model trained on the current all-pairs mix?

- Scale: pick the smallest scale at which the comparison can be read, for example the 5M B2 setting or R-LN-21M. Re-pretraining 21M/42M is allowed only if it fits the cap below.
- Controls: matched updates and matched training tokens, with the arms stated before any score.

## Pilot 2: depth curriculum at 21M

Run a small version of the 42M depth-curriculum draft (`programme_c/depth_curriculum_prereg_draft.md`) on R-LN-21M, so that the 42M preregistration is not frozen blind.

- Arms: continued training at increasing training depth with the draft's stabilizer, against continued training at r̄ = 3 for the same updates.
- The model-code change (depth limit lifted, re-injection) needs the parity test from §3 of the draft before any training.
- The draft's prior evidence stands: this tests training at depth, not untrained extrapolation, and depth comparisons are matched by expansions or FLOPs.

## Rules for both

1. **Preregister first.** Freeze a short spec for each pilot, with arms, endpoint, analysis and stop rules, before any run. A director review of each spec is not required before launch if it stays within these rules. I check them in parallel.
2. **Data:** v0.3.2 training split only (or its v0.4 views, byte-identical). No new sources. miniF2F, PutnamBench and the dev panel are never training targets. Evaluate on miniF2F Valid or the dev panel. miniF2F Test is reserved for confirmatory runs.
3. **Caps, per pilot:** ≤ 20 GPU-h and ≤ 100 core-h. Post a projection before launch, and stop and report if the projection exceeds the cap. Work may continue on swart into January (swart is reserved for January). No zahedi or Euler compute for these pilots.
4. **Hosts:** swart and ribeiro. Science may run one pilot on ribeiro through the standby agent LVR Ribeiro: Science writes the spec, the runner and the exact commands, and LVR Ribeiro executes and reports aggregates. Moving checkpoints and data between hosts goes through existing private access only, never public uploads.
5. **Public git:** aggregates and approved documentation only.
6. **Report:** one report per pilot with the result and the cost.

Other directions from Plum's list (value function, factorized AND-OR, hindsight replay, adaptive curriculum, premise retrieval, proof simplification and augmentation, self-play, DAPO/Dr. GRPO) are under discussion with Plum. Nothing beyond the two pilots is authorized by this note.
