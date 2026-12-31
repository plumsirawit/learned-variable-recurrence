# Programme I · Learning mathematical intuition

**Parked draft · 23 December 2026 · No work authorized**

Plum may revisit this proposal in 2027. There is no scheduled start, assigned operator, compute allocation or data request. Do not prepare, implement, collect, train, evaluate or merge this proposal into an active experiment. Activation requires a fresh owner decision and a frozen protocol. The [December milestones](../../handoff/notes_from_director/2026-12-22_december_milestones.md) stand. LVR Science can record related insights from work already in scope. Programme D family I (input injection) is separate.

## Three questions

1. **Local intuition.** Given a formal goal, which tactic looks promising before any search? A dense Transformer or R-LN may already have a strong answer. Lean can check a tactic without establishing that its successors are useful.
2. **Strategic intuition.** Does a guess about the route to a proof help coordinate several successive choices? A route could be “strengthen the induction hypothesis before induction.” A model can prefer induction locally and still choose the wrong generalization. A latent code counts as strategic evidence only if interventions support the claim.
3. **Learning intuition.** Can the prover improve its first guess on new families by revisiting precisely where its expectations conflicted with verified experience?

David Bessis describes System 3 in *Mathematica* and [his own account](https://davidbessis.substack.com/p/thinking-fast-slow-and-super-slow) as a deliberate practice of articulating intuitions, inspecting disagreements with reasoning, and reshaping one's understanding. This is a mathematician's account of learning. Our computational analogy makes no cognitive or neurological claim.

In LVR, System 1 proposes and forecasts. System 2 explores and checks formal consequences. System 3 would be a **training loop** that compares forecasts with those consequences and changes subsequent proposals. It needs no extra network at serving time. The same component can play different roles at different times. Recurrence within a forward pass, persistence across tactics, and learning across problems have different clocks.

## First test · Does persistence help?

Start with a small dense policy (provisionally D4 around 5M parameters) and a shared decoder. For a checked training trajectory $\tau=(s_t,a_t)_{t=0}^{T-1}$, let $s_t$ be the formal state before action $a_t$. Write $w_z=p_\phi(z\mid s_0)$ for a learned distribution over eight codes and $\pi_{tz}=p_\theta(a_t\mid s_t,z)$ for a complete tactic probability, including its terminator. Use a small learned code embedding. No semantic labels are assumed.

| Arm | Training likelihood for one trajectory | Search rule |
| --- | --- | --- |
| Plain | $\prod_t p_\theta(a_t\mid s_t)$ | Ordinary tactic sampling, including a matched restart baseline |
| Local mixture | $\prod_t\sum_z w_z\pi_{tz}$ | Draw a new code for each proposed tactic |
| Persistent mixture | $\sum_z w_z\prod_t\pi_{tz}$ | Draw a code at the root of each attempt and inherit it along its descendants |

Minimize negative log likelihood with exact log-sum-exp over the eight codes. Use the same theorem weighting, trajectory sampling and normalization in both mixtures. Hold the conditioning state $s_0$ fixed for both priors. A router recomputed from $s_t$ would test an additional adaptation hypothesis. Give a deterministic root-conditioned control the same access to $s_0$ to check the value of root memory alone.

**Primary contrast** is persistent versus local, paired by theorem and seed. Both have identical capacity, code evaluations and root information. Compare with plain for practical value. Code draws divide one total search budget. No free attempts per code. Keep separate frontiers per attempt with identical scheduling, duplicate handling, candidate counts and restart rules. Couple the first draws across paired trials. At $T=1$ the two likelihoods agree exactly for identical weights. A discrepancy there is a bug. Separately fitted weights can differ even on short proofs.

**Mechanism check.** Cross training objective (local or persistent) with inference (redraw or retain) on the same checkpoints. At a common verified prefix, hold state, prefix and random stream fixed and intervene on the continuation code. Measure changes in tactic probabilities, reached subgoals and verified completions. Compare with a uniform persistent draw and priors permuted across matched roots. A persistence benefit with no benefit from the learned prior supports coherent exploration. A learned strategic forecast needs evidence that assigning the right prior to the right theorem matters.

## Independent test · Can disagreement teach the first guess?

This comparison can use the plain policy even if the mixture fails. [Expert iteration](https://arxiv.org/abs/1705.08439) is the baseline for learning from search. The new question is whether directing the same update budget toward particular prediction errors adds value.

1. **Predict before search.** Freeze a proposal policy and, on training families only, record its ranking over a fixed candidate set and its forecast of a verified completion within a fixed continuation budget per candidate. A calibrated prediction head can supply that probability. The probability of generating a tactic and the probability of completing a proof after it are distinct.
2. **Check a common slate.** Apply each candidate in the original Lean context. For executable choices use the same continuation policy, seed schedule and allowance. Record rejected actions, verified completions, completed searches without a solution, and infrastructure failures separately. Timeouts never certify impossibility. Exclude incomplete infrastructure cases by a rule fixed before collection.
3. **Find reversals.** A high-ranked executable action exhausts its allowance while a lower-ranked alternative yields a fully checked proof. For example, induction may be legal in both attempts, yet only the attempt that first generalizes the accumulator finishes. This is evidence about a bounded search. Independent repeat trials can test whether a reversal survives search noise.
4. **Replay under controlled sampling.** From one immutable pool, compare uniform verified expert iteration, difficulty-matched replay and replay emphasizing reversals. Match family, depth, initial difficulty, candidate opportunity and available positives where possible. Use the same target construction, policy loss, training token budget and update count. Report unmatched coverage and repetition. Separately ablate an auxiliary loss predicting checked outcomes with versus without targeted replay. Compare the cost of collecting the common pool with cheaper ordinary expert iteration.
5. **Remove the teacher.** Freeze each student. On unseen families measure its first proposed tactic before any reranking or feedback. The primary learning endpoint is the fraction whose top choice leads to a verified proof under a common frozen continuation policy and budget. The continuation supplies a measurement after the choice. Also report one-shot full solves, first-action applicability, forecast calibration and end-to-end solves. Improvement confined to reranked search would leave the first-guess hypothesis unsupported.

A later factorial comparison can ask whether disagreement replay improves the learned root prior specifically. Keep a model capable of changing its mind. A finite search can miss a sound route.

## Six objections and tests

| Concern | What would distinguish the explanations? |
| --- | --- |
| 1. The Transformer may already supply intuition. | Test local accuracy and multistep coordination separately. Include ordinary dense and recurrent controls. A strong next tactic leaves the longer-horizon question open. |
| 2. The decoder may ignore the code. | Treat collapse as empirical. Measure occupancy, conditional output divergence at fixed states and performance after swapping codes. For a CVAE also report per-dimension KL and the prior–posterior gap. Balanced use alone proves little. |
| 3. The encoder may know the answer. | Restrict prospective inputs to the permitted root context. Test direct prediction from that context, stratify easy and difficult cases in advance, and exclude proof-dependent features at inference. A strong direct solution is a useful baseline. Future information reaching evaluation is leakage. |
| 4. A wrong guess can waste a search. | Measure lost solves, time to recovery and wasted expansions. Later compare fixed persistence, bounded restarts, a plain-policy fallback and sparse mixture-of-experts routing at matched total cost. Routing can save decoder work while still committing to the wrong proof. |
| 5. Current proofs may be too short. | The [B2 collection](../B2_collection.md) records 3,297 shortest-proof actions over 2,100 solved training theorems, about 1.57 per theorem. Its 1,875 multi-positive states need not represent distinct long routes. Recount lengths, branching and independent families on the future eligible corpus. Defer the persistence claim if support is weak. |
| 6. Diffusion may address a different problem. | Vary the proposal representation, refinement procedure and recurrent backbone independently. Track whether gains arise from better first guesses, bidirectional access to partial plans, revision of bad guesses or simply extra compute. |

### Separating recurrence, latent plans and diffusion

For a later study, fix the formal subgoal representation, conditioning information, verifier and downstream tactic policy. Cross dense versus R-LN, ordinary versus strategy-conditioned proposals, and autoregressive generation versus iterative denoising. Compare denoising with a compute-matched autoregressive draft-and-revise control. Within refinement, vary access to both sides of a masked plan and fixed versus flexible fill order separately, where feasible. Only generated or permitted input context may be visible. Never fill holes in a gold evaluation proof.

Measure valid first proposals, correction and corruption rates across revisions, verified downstream solves, and full costs. A denoising advantage alone supports a generation or revision claim. Attribute a synergy to recurrence only with an interaction estimate, for example the gain from persistence under R-LN minus its gain under dense. Mark noncomparable cells and leave any corresponding claims open.

## Continuous alternative and later options

A conditional VAE can learn a distribution over plausible plans. During training the recognition model $q_\psi(z\mid s_0,\tau)$ sees a successful trajectory. The prior $p_\phi(z\mid s_0)$ predicts a plan from the problem alone. The proposed loss is

$$
\mathcal L =
-\mathbb E_{q_\psi}\left[\sum_t \log p_\theta(a_t\mid s_t,z)\right]
+\beta\,D_{\rm KL}\!\left(q_\psi(z\mid s_0,\tau)\,\Vert\,p_\phi(z\mid s_0)\right).
$$

At evaluation only the prior is available. For a diagonal Gaussian, $z=\mu_\phi(s_0)+\sigma_\phi(s_0)\odot\epsilon$ with $\epsilon\sim\mathcal N(0,I)$. The dependence on the goal gives the perturbation direction and scale. Compare with deterministic conditioning, isotropic noise and the discrete mixture. Report reconstruction with hindsight only as a training diagnostic. See [Sohn, Lee and Yan on conditional generative models](https://papers.nips.cc/paper/2015/hash/8d55a249e6baa5c06772297520da2051-Abstract.html) and [Lynch et al. on latent plans](https://proceedings.mlr.press/v100/lynch20a.html) for precedents outside Lean.

For reference, I0 covers ordinary dense and recurrent policies, I1 value-guided search, I2 prediction of future formal states, I3 the discrete persistence test, I4 the CVAE, I5 a multimodal continuous prior, I6 interaction with recurrence, I7 adaptive plan duration, I8 diffusion and I9 auxiliary lemma invention. These are alternatives for future study. The disagreement test can cut across I0–I7. No sequence of launches is implied.

## Decisions to freeze before any future experiment

- **Eligibility.** Pin the allowed formal-only inputs, objective-specific permissions, provenance, Lean environment and code. Keep complete theorem families and derivative trajectories together. Use a fresh independent evaluation sample with prefix-safe environments. Respect existing quarantines and separate scoring authority. Exposed development goals, including the 710 panel, cannot establish independent transfer. No B2 data entitlement follows from citing aggregate counts.
- **Feasibility.** Count independent families and reference-path lengths (one, two to three, four or more actions) before fitting. Define the primary multistep stratum from external reference paths, never the candidate's successes. Check that tactic grouping has not hidden a full proof inside one action. Freeze the minimum meaningful effect, required discordant pairs, sample size and training and search seeds using disjoint pilot evidence. If support is insufficient, report feasibility only.
- **Fairness.** Freeze architecture, total and active parameters, training and tuning costs, trace sampling, search implementation, hardware, timing boundaries and stopping rules. Use equal end-to-end wall time per theorem including routing, generation, Lean and final checking for the primary persistence comparison. Also report equal-expansion results, verifier calls, CPU/GPU use, memory and failures. Charge all attempts. Require final proof replay under the same acceptance rules.
- **Analysis.** Report paired percentage-point differences in verified solve rate on the multistep stratum, gains and losses by theorem, all-goal results, per-seed variation and 95% intervals resampling whole theorem families with paired arms preserved. Measure the disagreement experiment separately by its first-choice endpoint. Freeze multiplicity handling before joint claims. An interval spanning both no gain and a meaningful gain is inconclusive. Preserve null results and cost regressions. Select no winner from exploratory ablations without fresh confirmation.

This document is a design record. Numerical choices are proposals pending the future data audit, resource decision and preregistration freeze.
