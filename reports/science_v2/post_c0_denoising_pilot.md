# Post-C0 pilot — Can denoising teach a recurrent model to correct its own errors?

**Proposed 21 December 2026 · Science on swart · Waiting for C0**

> **Do not begin this investigation until C0 is complete.** This includes implementation, data generation, profiling and training. Finish all C0 searches, run the analysis successfully, and push the final results and unchanged preregistered verdicts. Link that commit in the pilot preregistration. A completion marker alone is insufficient. If C0 stops early, report the blocker and leave this pilot pending.

This note proposes a separate experiment. It grants no compute. Start only with explicit owner authorization for this pilot and within the confirmed swart reservation. No unused C0 hours carry over. Leave C1, the existing C2 plan, H-comp, learned halting, Track D2 and Track E unchanged.

## Question and motivation

Can an ordered denoising curriculum teach a shared update to repair an imperfect answer, so that extra iterations improve exact accuracy **without any solution information at inference**?

[C0](c0_interim_status.md) varies the number of shared-block applications during tactic imitation. Its interim result at six loops was worse than at three. Search time limits complicate the interpretation. [v2-C](../v2C_conclusions.md) found that continuous states could drift over longer trajectories even with intermediate supervision. Neither comparison isolates the effect of a denoising curriculum. Preserve both original evaluations.

The proposed mechanism is that a model can learn to correct small errors and carry partial computations forward in a separate memory. There are two obvious shortcuts. It could copy a partially revealed answer during training, or learn to reconstruct valid symbols without solving the problem. The primary evaluation removes both shortcuts.

## Preserve the original idea, isolate one question first

The full proposal is to pretrain a solution autoencoder, teach a conditional one-step denoiser, then unroll the shared denoiser with persistent memory. Keep the problem available throughout. For a future Lean version, encode the proof state separately from the candidate tactic or proof.

For the pilot, use a fixed per-symbol one-hot solution encoding and argmax decoding. This gives exact clean reconstruction, including at unseen lengths. It removes the cost and ambiguity of fitting a VAE. **This tests the curriculum and memory only.** A learned autoencoder, variational prior and Lean transfer would each need a separate decision.

Let $x$ be the input, $y$ the answer, $c=E_x(x)$ the clean problem representation and $u=E_y(y)$ the fixed answer code. At training step $k$ of a rollout, supply an auxiliary noisy observation

$$
q_k = a_k u + \sqrt{1-a_k^2}\,\epsilon_k, \qquad \epsilon_k\sim\mathcal N(0,I).
$$

The shared transition $(z_{k+1},h_{k+1})=R_\theta(c,z_k,h_k,q_k)$ updates the continuous answer candidate and persistent memory. Start from a blank candidate and zero memory. Feed back the model's own candidate. Predict the clean symbols from each updated candidate with the same per-step cross-entropy, averaged over the rollout. Use the same parameterization and supervision across the four main arms. No loop index, learned halt head or reference rewrite trace enters these arms.

**At evaluation, every arm gets only the problem, its own evolving state and independent Gaussian noise in the auxiliary channel.** Set all $a_k=0$. Never use a corrupted reference, gold prefix, reference halting time or target-derived mask. Infer slot count from the input. With fixed randomness, replacing the evaluator's answers before inference must leave every prediction unchanged. Score only afterwards.

## Comparisons

| Arm | Training observation | State carried between updates | Purpose |
|---|---|---|---|
| A | Pure noise throughout, independent of the answer | Candidate and memory | Recurrent baseline with identical per-step supervision |
| B | Random permutation of D's noise levels within each rollout | Candidate and memory | Control for exposure to the same amount of answer information |
| C | D's ordered schedule | Candidate only, reset memory every step | Isolate persistent memory |
| D | Progressively clearer observations | Candidate and memory | Proposed curriculum |
| E | Existing discrete local rewrite with trace supervision | Discrete tape | Context for the task's difficulty, excluded from causal comparisons |

For D, use four updates and coefficients $(0,0.25,0.5,0.75)$ as the proposed starting protocol. Keep a fixed fraction of complete training rollouts fully blind in B–D (proposed 25%) to expose them to inference conditions. Pair these masks across arms. Freeze the schedule before scored training. B versus D tests ordering, C versus D tests memory, and A versus D tests practical benefit. A controls for recurrence within the synthetic task. Its objective differs from Lean C0.

Run E on the same fresh inputs only if an existing compatible checkpoint fits the cap. Otherwise cite the historical result separately. Do not train E or compare its historical score as a paired estimate.

## Bounded execution after approval

1. **Freeze first.** Follow the [research gate](research_gate.md). Record the C0 verdict, code revision, generator and split seeds, noise and feedback semantics, model dimensions, optimizer, training budget, precision, checkpoint policy, evaluation and stop rules in a short committed preregistration. Use the [v2-C generator](../../lvr/bench_v2c.py) with new development seeds and a dedicated dev-only path. The historical runner contains test evaluation. Keep it disabled. No locked synthetic tests, Mathlib, miniF2F, Track C reserve files or external data.
2. **Check feasibility.** On disjoint smoke examples verify clean codec round trips, reference arithmetic, label independence at inference, memory reset, gradient flow and tiny-batch overfit. Profile throughput before committing to the full run. Commit the common update count and projected cost from throughput alone before starting scored runs. Stop if checks fail or the complete primary comparison cannot fit.
3. **Primary task.** C-ADD, train on up to 8 digits, evaluate on fresh 8-, 12-, 16- and 20-digit dev examples. Use 1,000 per size, stratified by actual reference carry length. Use 16 digits as the sole primary size. Pin common panels and exclude training overlap. Target approximately 2M parameters, four arms and three paired training seeds (17, 18, 19). Match data order, parameter count, training FLOPs and tuning allowance. Use one shared recipe without arm-specific retries. Report actual costs and any mismatch.
4. **Evaluate blind.** Read the same trajectory at 1, 2, 4, 8 and 16 updates. Use one fixed noise stream per example, paired across arms, with no best-of selection. Report whole-answer exact match, symbol accuracy, wall time and counts of wrong-to-right and right-to-wrong transitions. Separately perturb one candidate slot after update 4 and measure recovery by update 8 versus an unperturbed copy. As a compute control, compare one 16-update trajectory with four independent 4-update runs using per-symbol plurality and fixed tie-breaking. Report actual cost, including repeated encoding. Never select a restart by correctness.
5. **Optional replication.** Only after a positive primary result and only if the remaining cap covers the full comparison, repeat A–D on C-EXPR mod 23, train depth at most 3 and evaluate at depth 6 on fresh dev data. Freeze its details before running. Otherwise defer it.

## Decision rule and budget

The primary statistic is D's paired change in 16-digit exact match from 4 to 8 updates. Also report D minus each of A, B and C at 8 updates, each arm's own depth curve, and whether D gains more from 4 to 8 than the controls do. If all arms improve equally, attribute no extra depth benefit to the curriculum. Show all seeds, paired item-level uncertainty and the number of initially correct answers lost. Three training seeds support an exploratory decision only.

- **Promising** if D gains at least 5 percentage points from 4 to 8 updates on average, beats each control by at least 3 points on average at 8, and each contrast is positive in at least two of three seeds. These are proposed engineering thresholds. A win warrants a separate transfer proposal. If independent restarts win at equal cost, state that limitation before recommending more recurrent compute.
- **Mixed or negative** if the threshold is missed. Distinguish a benefit from memory alone, denoising without an ordering advantage, increased accuracy without depth gains, and floor or ceiling effects. Stop after reporting. No rescue sweeps.
- **Inconclusive** if the feasibility check, leakage check, budget or reservation prevents a valid comparison. Preserve partial runs and report the reason. No automatic extension.

**Proposed cap for the entire pilot on swart** is 6 GPU-hours and 48 CPU core-hours, including profiling, evaluations, failures and any replication. Plan for 3–5 GPU-hours and 16–32 CPU core-hours for the primary study, subject to profiling. Spend at most 0.25 GPU-hours on feasibility, reserve at least 0.5 GPU-hours for scoring and stop at the earliest limit. Log cumulative usage and forecast the next job before launching it. The reservation end overrides all estimates.

**Scale relevance.** Error correction and a persistent state could transfer to larger models if longer rollouts remain useful under equal compute. Arithmetic has unique answers and aligned slots. Lean admits multiple proofs, variable lengths and expensive verification. Larger models may solve more cases in one pass or benefit more from search. A synthetic win cannot establish Lean performance or select the 1B architecture.

**Deliverable.** Push the preregistration, reproducible code and configs, per-seed metrics, depth curves, costs, failures and a short recommendation to the science branch. Update the status log and email the owner. Stop for review before learned codecs, Lean training, scaling or further compute.

## Related work

- [Drozdova et al., Diffusion as a Training Curriculum for Timestep-Free Iterative Reasoning](https://arxiv.org/abs/2609.01449) motivates the ordered curriculum and persistent memory. The short rollouts, candidate feedback and blind training fraction here are pilot adaptations.
- [Latent Diffusion for Language Generation](https://arxiv.org/abs/2212.09462) motivates the deferred solution autoencoder.
- [Pythagoras-Prover-Diffusion-4B](https://huggingface.co/Pythagoras-LM/Pythagoras-Prover-Diffusion-4B) provides a Lean comparison based on tactic masking.
