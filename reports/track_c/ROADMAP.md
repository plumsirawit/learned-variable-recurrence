# Historical roadmap and hypothesis ledger

**Closed by owner decision, 19 December 2026.** This records earlier priorities. No follow-on work is scheduled. See the [integration report](INTEGRATION.md) and [closure decision](OPERATIONS.md#owner-closure-decision--19-december-2026).

Initial ranking on 18 December 2026. This ranks information gained per experiment. Only [C01](hypotheses/C01.md) is frozen in this initial list. See [verification register](literature/audit.md) for scope of paper checks.

| Rank | Hypothesis and source of improvement | Closest work and remaining question | Falsifier and confounds |
|---|---|---|---|
| 1 · H1/H2 | Partial transitions reveal hidden applicability beyond the initial goal. Reuse the residual or condition the next action on it. | VERITAS, OProver, Repair/Retry, TacticToe. Separate information from execution on an identical menu. | C01 gate, +1 pp with paired uncertainty over both controls. A change only under execution is a state transformation effect. |
| 2 · H2 | A policy estimating marginal coverage per verifier cost can avoid spending its budget on equivalent candidates. | 3D-Prover, Ross et al., Dynamic Strategy Priority, Cost-Quality router, BudgetPV. Estimate overlap in proof closures conditional on previous misses with direct paired outcomes. | Reject if the solve curve is dominated by static coverage, cost-first or logp plus lexical selection once overhead is charged. Cheap trivial goals and timeout censoring can fake a win. |
| 3 · H1 | A compact, typed event memory shared across sibling states can avoid repeating invalid arguments or reuse a binding. | PropLogic, COPRA, OProver, Graph2Tac. Test transfer across nodes after removing exact repeats and supplying the same accessible names. | Require a verified gain against resampling with extra compute, explicit history, one repair, shuffled events and another theorem's history. Losing to a dictionary or removing only duplicates defeats the latent-memory claim. |
| 4 · H3 | A learned termination decision at a change in subgoal structure reduces failed steps for a reused argument-binding sequence. | Option-Critic, DreamCoder, Nazrin and the internal macro proposal. Transfer variable termination to unseen proof shapes. | Compare against fixed-length, shuffled boundaries, mined templates and flat policies on the same primitive traces. Require fewer decisions and preserved primitive success at equal total verifier work. First inventory long trajectories including atomization failures. |
| 5 · H4 | Fixed-depth local updates on only changed subterms may reuse computation across steps without extrapolating an implicit counter. | Universal Transformer, ACT, recurrent depth, CLRS, Graph2Tac. Test incremental reuse with exact invalidation of affected context. | Reject if the same graph with full recomputation wins at equal cost or cached logits diverge after binder changes. Compare matched-width, deeper untied, fixed/random depth and additional external samples. |

## Path to graduation

1. Screen on a deterministic CPU Lean menu. Collect all outcomes, explicitly including the final action. Use file holdout, report novelty of constants, costs, failure counts and exhaustive headroom. No inference about generative policies from this screen alone.
2. After instrumentation checks, freeze a new Mathlib **train** pilot with Ribeiro's v2 prefix states. Log same-goal complete slates, 8 candidates each, preserving rank, logp, cost and verification. Start with 128 train theorems per base, double only if there are fewer than 30 discordant decisions and compute warrants it. Keep failure text in local storage. Check identical replay and report unavailable prefixes and restart exclusions. Do not use v1 P2 failures as clean labels.
3. Before any dev search, preregister full controls and power. Two bases (EI-r2 and BFS step), each representation fixed, atomic and +auto separate. Include a no-memory reranker trained on the same observations. Measure solved vs cumulative Lean time, generation FLOPs, total elapsed, peak memory and attempts. Use isolated runs with budgets 64/128/256 calls initially. Reinvest savings online. With identical proposals, changing ranking after a binary failure is equivalent to precomputing a list. Demand information beyond the attempted set.
4. Promote only a surviving effect. Request GPU work through reports/handoff/proposals on this branch with version pins, checkpoint hashes, symmetric tuning, cost estimate, stopping rule and exact commands. Before scaling, test two sizes within one architecture, data fractions 25/50/100%, three paired seeds, matched compute and matched examples. Report by context size, depth and held-out families. Refit a larger baseline and compare extra samples at equal resources. Open a fresh, owner-coordinated locked split once. Existing P2 and miniF2F comparisons are exploratory context.

## Update before C01 readout

[C02](hypotheses/C02.md) isolates a ceiling for ranking at fixed portfolio coverage. [C03](hypotheses/C03.md) opens an independent direction under H4. It asks if a shared local policy can avoid compounding errors by choosing which endpoint to update. The screen is cheap enough to run alongside the Lean analysis. A failure against two independent attempts stops the direction at this scale.

## Pivot after two-ended rewriting

The confidence controller failed in [C03](experiments/C03.md), but [C05](experiments/C05.md) isolated a significant benefit from preserving one trajectory per direction compared with a retry under input symmetries. Keep the endpoint change as a search baseline. [C06](hypotheses/C06.md) tests the paired effect with real Lean imports and [C07](hypotheses/C07.md) asks whether learned selection of a reusable prefix adds anything to exact intersection checking. These are distinct claims. The oracle ceiling in C02 concerns reordering at full coverage, while a failed-path read may change which trajectories exist at all.

## Pivot after the corrected library readouts

[C01](experiments/C01.md) fails its effect-size gate and reverses on the named source subset. [C02](experiments/C02.md) rules out the targeted exhaustive sorting benefit on this menu. [C04](experiments/C04.md) gives little support for timing memory. [C06](experiments/C06.md) finds complementary short rewrites but fails the cost gate. Stop promoting these mechanisms. [C08](hypotheses/C08.md) tests the much simpler size control on prefix Mathlib in the official train split. An early-call comparison still needs an optimal fixed subset chosen for that exact budget.

## Cost and diversity

[C09S](experiments/C09S.md) finds that direct pairwise prediction does improve the choice from a single fitted model, but the fixed pair rfl and grind only already approaches saturation. Transfer [C09](hypotheses/C09.md) to the C08 prefix slate, where full grind is available. [C10](experiments/C10.md) also weakens the case for a new memory controller on the braid task. Preserve plain reversal as a control. Avoid a new grid without a mechanism for predicting productive prefixes.

## After the portfolio studies

[C11](experiments/C11.md) shows the importance of mixing fixed policies at the same cost. [C12](experiments/C12.md) changes the reachable outcomes, but its small classifier loses even to the fixed probe continuation. Stop investing in this feedback representation. [C13](experiments/C13.md) suggests that verifier cost control may merit study with explicit per-goal fallbacks. Replicate the two execution signals in [C14](hypotheses/C14.md) before considering online deployment work. Include aesop as a strong root solver in any follow-up. Keep the hard goals in the denominator.

## Two new discriminators

[C15](hypotheses/C15.md) holds the hidden network fixed and changes how it estimates marginal yield on real project-train goals. The strongest discriminator is against separate estimates of successes and heartbeats with the same population optimum. [C16](hypotheses/C16.md) probes a different possible source of effective recurrence, preserving object identity during exact rewrites. A non-neural solver gets the very same tracking mechanism. Pay attention to performance when scaling the number of actions independently of the word length.

## Stronger counterfactuals after C16

1. [C16V](experiments/C16V.md) found that a simple admissible search already beat the successful network at similar elapsed cost. Prefer testing a learned decision *inside* conventional search. [C18](hypotheses/C18.md) tests that decision with a stronger decomposition and a new number of strands.
2. [C17](hypotheses/C17.md) tests variable correspondence in real Mathlib branches. Explicit premise access is part of the intervention. Transfer requires a subsequent problem with no oracle slate and a fixed retrieval control.
3. If these fail, avoid scaling the braid model. On real proofs prioritize state tracking under changed scopes, per-file setup measurement, and making more useful actions reachable per unit verifier time. Supplying exact correspondence may be impractical in open search. Measure the cost and error of producing the correspondence itself.

## Resource allocation after C20

The conditional head helps relative to its own diagonal. Its negative against the simplest cost bins and the failure of exact variable matching on short Mathlib rewrites argue against a neural deployment. Finish [C19](hypotheses/C19.md) and [C21](hypotheses/C21.md) as independent checks of practical baseline quality. C19 measures dropping calls. C21 measures changing which tactic gets the budget. Keep the 501 remaining uninstrumented sparse files untouched. Do not tune against negative replication outcomes.

## Cycle decision after C21

Close the allocation series under the [original stopping rule](hypotheses/C21.md). [C19](experiments/C19.md) missed exclusive recall and [C21](experiments/C21.md) missed clean acceptance. Preserve the cheap table as a comparator under [C00P](experiments/C00P.md) sensitivity. No GPU graduation. Next validate top-level proof spans on old files with nested assignments, structural fields and ordinary declarations. Preserve all 501 files. Then compare an open generator with matched-budget controls in a separate preregistered train pilot if complete candidate logs become available. [Ribeiro handoff](../handoff/proposals/2026-12-19_c21_control.md)

[C00S](experiments/C00S.md) completed the old-file syntax check. Require agreement with the outer declaration body and clean proof compilation separately in future source studies. No unflagged displacement was observed on this enriched sample. This is insufficient to certify all historical data. Next prioritize complete harness-v2 train slates and the reuse controls in the [updated literature register](literature/audit.md#protocol-checks-after-c21--19-december).
