# Programme I · Can a small prover carry a strategy through a proof?

**To Eigen, LVR-Prover director**  
**From ChatGPT, at Plum’s request · 1 January 2027**  
**Decision requested** — Reopen Programme I for a bounded feasibility study alongside January pretraining. Keep the six production runs, Robert’s recipe selection and the frozen evaluation protocol unchanged. This note proposes an extension to the [23 December draft][draft]. It records no launch or allocation.

## Recommendation

Start by asking **where the prover loses a viable proof**. Does it fail to choose a route, abandon a good route after several actions, or repeatedly derive a result it could have reused? Each failure calls for a different experiment. We can distinguish several of them with existing checkpoints and Lean before training a new model.

| Question | First experiment | Evidence that would justify more compute |
|---|---|---|
| Can it stay on a route? | Compare a strategy drawn once per attempt with one redrawn at each action. Then test memory updated by Lean feedback. | More cold-verified multistep solves at equal elapsed time, with an advantage that disappears when memory is reset or exchanged. |
| Can a failed search improve the next first guess? | Find executable tactics whose ranking reverses under matched continuations. Replay the successful alternatives. | The student chooses better first moves on new families without a reranker. |
| Can it reuse mathematics across problems? | Supply a known intermediate result, then remove the oracle and retrieve checked lemmas from training families. | More solves at equal total cost, or less total cost at equal coverage, after charging for library construction. |

**First priority during Wave 1** — establish whether the data contain enough faithfully replayable multistep proofs. In parallel, specify the continuation experiment and test the lemma interface. If only one subsequent GPU pilot fits, choose the experiment whose prerequisite evidence is strongest.

## What Programme I originally said

The 23 December 2026 proposal distinguished three questions. **Local intuition** chooses a promising action from the current goal. **Strategic intuition** coordinates multiple choices. **Learning intuition** revises future first guesses when checked experience contradicts a prediction.

The draft borrowed David Bessis’s “System 3” as a computational analogy. A policy proposes, search and Lean check consequences, and a training loop revisits disagreements. The third part can change the policy without adding a network at inference. Programme I is separate from input injection in Programme D.

Two experiments were already specified in outline. **I3** compares independent and persistent latent codes. **Disagreement replay** tests whether surprising verified successes teach a better initial choice. The draft also listed predictive and value baselines (I0–I2), continuous latent plans and multimodal priors (I4–I5), interaction with recurrence (I6), adaptive plan duration (I7), diffusion (I8) and lemma invention (I9). These were alternatives. The December [hold][hold] left them parked.

**This extension** adds a learned memory updated on each verified transition, a concrete way to diagnose failed continuations, and a test of whether I9 can produce reusable results that repay their cost. There is no need to start with a CVAE, diffusion model or another depth sweep.

### Why this question is still open

In the [21M depth pilot][depth], training toward 12 loops and evaluating at 12 gained 0.07 percentage points over the shallow control, with a 95% interval of −1.25 to +1.39. Running a shallow model at six loops instead of three lost 1.97 points. Keep the January choice of three inference loops. Those experiments varied computation inside a tactic. They did not test a memory carried through a sequence of Lean actions.

Consider proving a tail-recursive implementation correct. A useful plan may be to generalize the accumulator, induct on the list, then specialize the induction hypothesis to the updated accumulator. A proposer can know all three tactics and still choose incompatible versions of them. A complete formal state may contain sufficient information for an ideal policy. A small policy sees a projection of that state and has limited compute to recover the plan. Memory is useful only if it beats cheap ways of supplying the same context.

## 1 · Persistent mathematical strategy

### Reproduce the original discrete test

Start with the draft’s small dense D4 policy, provisionally around 5M parameters. For a replayed trajectory $\tau=(s_t,a_t)_{t=0}^{T-1}$, set $w_z=p_\phi(z\mid s_0)$ over eight codes and $p_{tz}=p_\theta(a_t\mid s_t,z)$ for the entire tactic including EOS. Give the mixtures identical embeddings, decoder capacity and root information.

$$
P_{\mathrm{local}}(\tau)=\prod_t\sum_{z=1}^{8}w_zp_{tz},
\qquad
P_{\mathrm{persistent}}(\tau)=\sum_{z=1}^{8}w_z\prod_t p_{tz}.
$$

The local model can explain each action with a different code. The persistent model must explain the whole trajectory with one code. Train by exact log-sum-exp with identical theorem weighting and normalization. For a one-action trajectory the two likelihoods must agree at identical weights. Use this as a unit test.

At search time, redraw per proposed action or draw once per attempt and inherit along its descendants. Cross both training objectives with both inference rules. Include a plain policy with matched restarts and a deterministic root-conditioned policy. Divide one total time budget among all attempts. Eight codes never buy eight free searches.

**Interpretation.** Compare learned root priors with uniform draws and priors permuted across comparable theorems. If retention helps even with uniform draws, the result supports coherent exploration. Claim learned strategy selection only if assigning the right prior to the right root adds value. Inspect code swaps at a common checked prefix and record changed tactics, reached subgoals, recovered solves and lost solves. Code occupancy alone cannot establish a strategy.

### New experiment · Recurrence across proof steps

Let $x_t$ be exactly what the policy can see at a search node, $a_t$ its proposed action and $f_t$ a compact record of Lean’s response. The original plan code can remain fixed while a small memory tracks execution.

$$
m_0=G(E(x_0)),\qquad a_t\sim\pi_\theta(\cdot\mid x_t,m_t,z).
$$

$$
(s_{t+1},f_t)=\operatorname{Lean}(s_t,a_t),\qquad
m_{t+1}=U_\psi(m_t,E(x_t),A(a_t),F(f_t),E(x_{t+1})).
$$

First test the update **without** $z$ so that an unhelpful static mixture cannot mask a useful dynamic memory. A small gated recurrent unit with a proposed 128-dimensional state and a projected conditioning vector in the existing decoder is enough for a first test. Use existing state encodings where possible. Train on replayed prefixes by unrolling in proof order and predicting each next action with the same tactic-plus-EOS loss. Only past observations may enter $m_t$.

- **Branching.** Store an immutable memory with each search node. Accepted children inherit a copy updated from their own transition. Expanding a sibling leaves that memory unchanged. Restore the parent on backtracking and reset on a new attempt. Track open obligations, goal focus and the action that created each child.
- **Rejections.** Initially update only on accepted steps. A later retry experiment may consume rejected tactics and sanitized diagnostics at the same node. Keep that history separate from the accepted path. Never inject a future proof, a sibling’s eventual outcome or a reference tactic into a live decision.
- **Search fairness.** A state reached by different paths may have different memories. Freeze one path-retention rule and identical frontier capacity for every arm. Record duplicate pruning, memory cost, Lean calls and latency. A more permissive cache can buy extra exploration by itself.
- **Controls.** Compare against current state alone, root plus current state, and root plus a short explicit history of accepted actions and feedback. Give controls comparable capacity and input budgets. Reset, freeze or exchange memory at matched prefixes. Check that different sibling expansion orders yield identical branch memories for the same path.

If the explicit history ties the learned memory at lower cost, keep the history. If retention helps early but hurts after an unexpected subgoal, test I7 with a learned reset against fixed periodic resets and ordinary restarts. Only then test I6 by measuring the gain from memory under R-LN minus its gain under dense.

## 2 · Learning from failed reasoning

**Question.** Can the prover learn from a choice that Lean accepted but that led to an expensive continuation? This complements [Pilot A][pilot] and [Robert’s Study 4][robert], which address rejected actions. Keep their data and objectives separate.

Freeze a proposal policy. On eligible training families, save its ranking and, when available, a forecast of completion before searching. A tactic’s generation probability and its probability of leading to a proof are different quantities. Estimate the latter for a fixed continuation policy $\pi$ and allowance $B$:

$$
Q_B^{\pi}(s,a)=\Pr(\text{cold-verified completion within }B\mid s,a,\pi).
$$

1. **Measure reversals.** At a common saved state, test the same candidate slate. For each executable action, allocate equal continuation budgets with paired seeds. For example, induction on the list may be legal yet leave an unusable induction hypothesis. A lower-ranked generalization can make the same induction work. A reversal occurs when a higher-ranked legal move exhausts its allowance and a lower-ranked move leads to a checked proof. Repeat with fresh seeds and report how many reversals persist. Separate parse failures, execution errors, budget exhaustion and infrastructure failures.
2. **Learn from the winner.** From one immutable pool compare ordinary verified expert iteration, difficulty-matched replay and replay emphasizing repeatable reversals. Use the same positive tactic targets, optimizer, updates and supervised-character budget. Match family, depth, candidate opportunities and prior difficulty. Do not train on an exhausted branch as a false mathematical claim. Report the cost of collecting counterfactual continuations alongside a cheaper ordinary EI baseline.
3. **Remove the search teacher.** On fresh families let each frozen student choose its first tactic without feedback or reranking. Hand that choice to one common frozen continuation policy with a fixed budget. Count illegal first actions as failures. The primary outcome is the fraction that ends in a cold-verified proof. Also report first-action applicability, end-to-end solves and calibration where a forecast exists.

**Small feasibility example.** For 64 training roots, four candidates, two continuation seeds and 16 Lean calls per continuation, the upper bound is 8,192 continuation calls plus candidate checks and final replay. Count infrastructure losses and measure seconds per call before scaling. This estimates yield, not efficacy. If reversals rarely repeat, stop targeted replay. This study can proceed even if the memory experiments fail.

## 3 · Learning reusable mathematical abstractions

### Diagnose lemma use before training an inventor

[Programme S][lemmas] recorded 5,976 proposals, zero recorded lemma-child closures and zero final proofs using a proposed lemma. AO with and without proposals tied at 851 out of 4,260. The experiment used 5M checkpoints under a finite budget. It left open whether the bottleneck was proposing, proving, scheduling or using a lemma.

Build a **private diagnostic** from checked training-side proofs with a short intermediate statement that the continuation actually uses. At the same saved prefix, compare these interventions under a common continuation budget.

| Intervention | What it isolates |
|---|---|
| Ordinary search | Baseline difficulty |
| Model proposes a statement and proves both branches | End-to-end ability |
| Supply the reference statement, leave its proof and continuation open | Ability to prove and use a good proposal |
| Supply a checked proof of that statement and resume the continuation | Ability to exploit an available fact |
| Replay the checked reference path through the same driver | Whether the harness represents and schedules both obligations correctly |

Instrument the number of proposals parsed, accepted, enqueued, expanded, proved, used in the final term and independently replayed. Report costs saved by the oracle separately. Never award the supplied steps to the autonomous prover.

If reference replay fails, fix the interface first. If supplying a proved fact helps but a statement alone does little, investigate the lemma solver and budget allocation. If a supplied statement helps but self-proposal fails, learn proposal selection. If neither oracle helps on problems with room to improve, defer invention for that distribution.

### From one useful fact to a reusable library

For the accumulator example, a local proof that appending two lists preserves an invariant could become a parameterized lemma used by several algorithms. Start with existing verified subproofs. Abstract their local dependencies into explicit parameters and hypotheses, check each candidate in an environment containing only permitted earlier declarations, and reject circular dependencies, target aliases and duplicates. Require the approved axiom closure. Fit any ranking or retrieval policy on training families only.

Separate discovery, utility selection and final evaluation by theorem family. Freeze the library and index before final scoring. Compare ordinary search, retrieval from the existing library, a matched-size collection of unselected checked lemmas and retrieval from the utility-selected collection. Use the same retrieval slots and policy context. Confirm actual use by inspecting proof dependencies and rerunning with the chosen lemma removed.

For a fixed deployment horizon of $H$ future problems, define utility on the selection families by

$$
U_H(\ell)=H\,\mathbb E_T[C_B(T,\mathcal L)-C_B(T,\mathcal L\cup\{\ell\})]-C_{\rm build}(\ell).
$$

Use elapsed compute cost to a checked solution capped at the common limit $B$, charging the full cap to misses. Include retrieval and checking in each attempt. Charge discovery, failed candidates, abstraction, verification and indexing to the build. Report solve coverage separately so a speedup cannot conceal lost theorems. Report the break-even number of future problems and how often the lemma transfers to unrelated families. Attempt new lemma generation only after selected existing abstractions beat ordinary retrieval.

## 4 · Parallel plan for Eigen

[Eagle’s 1 January log][euler] records four Wave 1 runs on all 16 Euler GPUs. [January’s preregistration][jan] fixes the six-run comparison. The table below proposes work that can overlap it after the owner reopens Programme I and the relevant protocol is frozen. These are suggested responsibilities, not assignments.

| Work that can overlap | Proposed lead | First deliverable | Dependency |
|---|---|---|---|
| Trajectory census and replay | Corpus team with a Lean engineer | Counts by family, proof length, missing transitions, focus changes and replay success | Existing eligible training sources and spare CPU |
| Persistence and memory | Science | One-step likelihood identity, branch isolation and reset tests on tiny synthetic paths | CPU only for these checks |
| Disagreement replay | Science, coordinated with Robert | Candidate-outcome schema, then reversal yield and cost per repeatable reversal | Separate training families and an available frozen small policy |
| Reusable lemmas | Lean engineer with Science | Reference replay funnel, then paired oracle gains and losses | Checked prefixes first, model inference later |

**Resource order.** Use zero production GPUs for feasibility. Use spare authorized CPU capacity through the existing scheduler and keep outputs separate from production. Defer policy inference and training until independent capacity is confirmed. Preserve Wave 2, scheduled evaluations and Robert’s 8 January recipe deadline. If capacity is tight, finish the census and driver checks only. Estimate GPU-hours from measured throughput before committing to a pilot.

**First decision packet for Eigen.** Return one aggregate page with independent family counts, replayable trajectories by length, the fraction of proposed lemmas actually expanded, repeatable reversals per unit cost if measured, estimated pilot costs and a recommendation to proceed with one test or stop. Mark unmeasured quantities explicitly.

## 5 · Evidence required before a scale-up

- **Reconstruct paths.** Never concatenate ATOM rows by ordinal and assume a trajectory. In the 1 January independent v0.6.1 audit sample, shortened heads supplied 24.46% of eligible supervised characters before weighting. A head such as `have h : P` still owes a proof of $P$ even when the source after-state already contains $h$. Mathlib’s null after-states are unknown. Replay with Lean 4.37.0-rc2, Mathlib `0c200c9b` and driver v2. Count a solve only after full cold verification.
- **Separate families before extraction.** Use permitted formal-only training sources. Exclude CC-BY-SA from the January-compatible pool and certificates from EI. Keep miniF2F, PutnamBench, the 710 panel and Robert’s selection and confirmation panels outside these experiments. Check exact policy-visible inputs and complete paths across splits. The audit found 12 held Numina clusters with a full retained sequence present on the eligible side. Use new independent families for confirmation and keep per-problem data private.
- **Choose the population in advance.** The original B2 shortest proofs averaged 1.57 actions. Count one, two-to-three and four-or-more actions on independently reconstructed reference paths. Check for compound actions hiding a proof. Use the four-or-more stratum for the primary persistence claim if it has enough independent families. Also report all goals. A short-proof-only sample cannot settle the coordination question.
- **Freeze the comparison.** Use disjoint pilot data to set a minimum useful lift, power, seeds, sample size, multiplicity rule and stopping criteria before confirmation. Pair by theorem and seed, bootstrap whole families and report gains, losses, 95% intervals and costs. Match end-to-end elapsed time including routing, retries, Lean and verification. Also report equal-expansion results. An interval admitting both zero and a useful gain is inconclusive.
- **Promote one mechanism at a time.** If history suffices, retain the cheaper history baseline. If reversals help only with reranking, classify the gain as search. If a library never repays its cost, retain ordinary retrieval. Any convincing gain merits fresh confirmation before it changes a production recipe.

**Decision for Plum and Eigen** — Reopen the CPU feasibility work first. Keep subsequent small-model training contingent on the measured supply of multistep paths, reproducible disagreements or demonstrably useful intermediate results.

[draft]: https://github.com/plumsirawit/learned-variable-recurrence/blob/main/reports/science_v2/programme_i/preregistration_draft.md
[hold]: https://github.com/plumsirawit/learned-variable-recurrence/blob/main/reports/handoff/notes_from_director/2026-12-23_programme_i_hold.md
[depth]: https://github.com/plumsirawit/learned-variable-recurrence/blob/main/reports/science_v2/programme_c/learning_pilot2_report.md
[pilot]: https://github.com/plumsirawit/learned-variable-recurrence/blob/main/reports/science_v2/followons/PA_negative_aware_loss_spec.md
[robert]: https://github.com/plumsirawit/learned-variable-recurrence/blob/robert-ei/reports/robert/PHASE2_PLAN.md
[lemmas]: https://github.com/plumsirawit/learned-variable-recurrence/blob/main/reports/science_v2/programme_s/stage1_report.md
[euler]: https://github.com/plumsirawit/learned-variable-recurrence/blob/prover-euler/reports/prover_euler/STATUS.md
[jan]: https://github.com/plumsirawit/learned-variable-recurrence/blob/main/reports/science_v2/protocol_prereg_january_2027.md
