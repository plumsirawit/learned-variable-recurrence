# Programme L · microlean for faithful Lean replay

**Parked research proposal · 24 December 2026 · Unassigned**

There is no start date, designated operator, machine, compute allocation or data request. This draft authorizes no implementation, run, change to verification, admission or release. Activation requires an explicit owner decision and a frozen protocol. All current work continues independently. The letters B and C below name two design options for microlean. The existing E-Fast experiment uses its own arm labels.

## Question and order of work

How much of the cost of checking supervised Lean transitions can we remove while preserving exactly what the training example claims?

1. **Option B first.** Build a small native application around the pinned Lean implementation. Reuse work that is identical across cases. Let Lean execute each original action and check its proof.
2. **Option C only after B.** If a few common actions still account for enough time, specialize a restricted subset. Require evidence for the transition as well as the proof. Route everything else to the ordinary verifier.

The experiment succeeds if the same fixed workload produces the same audited results with lower total cost. A useful outcome may be to stop after B.

## Starting evidence

The [five-parent development observation](https://github.com/plumsirawit/proto-lean-corpus/blob/ee042891a426b06ce8a8c3b98db0a1a02418d098/docs/track_e/STATUS.md#L6847) took 1.31 seconds with the combined verifier and a shared prefix, against 8.56 summed individual seconds. Reverse order and repeated parents agreed. This measures a favorable group. It leaves open how often such groups occur and what isolation costs.

In a [32-worker comparison](https://github.com/plumsirawit/proto-lean-corpus/blob/ee042891a426b06ce8a8c3b98db0a1a02418d098/docs/track_e/STATUS.md#L7370), the first reference and compiled, indexed passes took 1,003.95 and 529.08 seconds respectively for 10,010 actions. Both yielded 10,000 matches, eight metadata holds and two input holds. Those are verifier timings. A speed claim for Programme L must beat the **compiled, indexed** implementation over the full path, including costs common to both arms. Reuse prior engineering and record the exact baseline revision at activation.

## What does acceptance mean?

Fix an environment E, an original source position and an input x. Let L be canonical Lean replay under the project's existing checks and M be microlean. The one-sided requirement is

$$
\{x : M_E(x) = \mathrm{ACCEPT}\} \subseteq
\{x : L_E(x) = \mathrm{ACCEPT}\}.
$$

There are two distinct claims.

- **Theorem.** The original kernel accepts the closed proof of the intended declaration with its original type, universes and allowed dependencies. No extra axioms, hidden `sorry`, unresolved metavariables, target leakage or future declarations. Preserve all existing project checks on the proof and its provenance.
- **Training transition.** If M accepts original action a in state s with successor t, canonical replay of **that action from that state** must succeed and yield the same ordered successor under the frozen comparison. Bind the whole chain to the original source, parent and action identities, then verify the final declaration. With a unique local `h : P`, `exact h` and `assumption` may close the same goal with the same proof term. Checking the term alone cannot establish which action produced it.

For a recorded action, the one-sided condition refines to

$
M_E(s,a) = (\mathrm{ACCEPT},t) \implies
\exists u,\; L_E(s,a) = (\mathrm{ACCEPT},u) \land u \simeq_E t.
$

Compare ordered goals, local declarations and let values, local instances, types, binder information, universe constraints, assignments and dependencies shared between goals. Preserve the exact visible training text, output commitments and proof checks used by the reference. Permit renaming of internal fresh identifiers only through a consistent bijection that preserves all references and observable outputs. If the comparator cannot establish this relation, hold the case. Matching pretty-printed goals or a final proof hash alone is insufficient.

| Verdict | Evidence and handling |
| --- | --- |
| ACCEPT | Every applicable claim is established. During research, still compare with independent fresh replay. |
| REJECT | The reference establishes a definite failure for the same input. Preserve its reason and evidence. |
| UNKNOWN | Unsupported syntax, uncertain environment, incomplete evidence, timeout or resource failure. Replay from a clean reference state. If unresolved, retain the hold. |

Keep the initial verdict and the fallback result separately. Never convert an infrastructure failure into a mathematical rejection. A replay match confers no screening, training, admission or release rights.

## B · Native worker with isolated reuse

Use Lean's own parser, elaborator, tactics and kernel. A worker may remain alive across requests only while its reusable state is demonstrably isolated. A long-lived process is one possible implementation. A fresh child from a clean checkpoint is another. Retain all mandatory fresh-case checks and charge for them.

| Arm | Change from the compiled, indexed baseline |
| --- | --- |
| B0 | Fresh invocation per case. Keep a separate canonical reference for correctness. |
| B1 | Reuse only the immutable imported environment. |
| B2 | Restore an exact pre-action command checkpoint in an isolated case, charging for construction and restoration. |
| B3 | Combine import reuse and checkpoint reuse, grouping only by exact compatible prefixes. |

Key imports by toolchain and binary identities, transitive module artifacts, plugins, options and verifier revision. Key checkpoints additionally by module and source context, exact preceding command bytes, parser and elaborator state, scoped notation, namespaces, open declarations, local settings and relevant inputs. Restore only at safe command boundaries before the target. Reconstruct any remaining path to the action faithfully. Never import the completed target module to obtain its own prefix.

Give each case private mutable state, messages, counters, tasks and resource limits. Exclude untracked effects from reuse. Test cold starts, cache invalidation, stale or poisoned entries, reordered and repeated cases, failed predecessors, worker restarts and different concurrency levels. A hit must survive independent reconstruction. A miss takes the clean path.

For a group of k cases, let F be incremental checkpoint setup, r the mean cost per restored case including validation and misses, and b the mean B0 cost. Reuse pays only when **F + k r < k b**. Estimate the distribution of group sizes before optimizing large groups. Report singleton overhead and the weighted result for the actual workload.

## C · Restricted action specialization

Open this phase only after B passes the correctness checks, the cost breakdown is reproducible and the residual time in eligible actions could justify the work. If those actions consume fraction p of total time, even eliminating that work entirely gives at most 1/(1 − p) speedup with everything else fixed. Measure time share alongside action frequency.

Start with `exact h` where h resolves unambiguously to a local proof of the identical goal type, with no metavariable instantiation, coercion or search. Consider `assumption` separately, then single-binder `intro` and simple `constructor` only with explicit rules for name generation, subgoal order and dependencies. Ambiguous names, custom syntax, effects, unresolved instances and any unmodeled behavior yield UNKNOWN. Do not silently rewrite the recorded tactic.

For each rule, specify the input predicate, witness, successor construction and evidence connecting the result to the pinned Lean action. Prefer calling the actual Lean primitive where its applicability is established. An independent implementation stays experimental until its correspondence is justified for every supported input. A clean differential test run cannot prove the subset claim. Wherever that argument is missing, canonical replay remains decisive and its cost stays in the measured path.

## Pilot and decision rules

The smallest future pilot needs one CPU development session and handwritten Lean fixtures. No GPU, private corpus or cluster reservation is needed for that step. First produce a fresh reference trace, an independent comparator and negative controls. Include two actions yielding the same proof, swapped dependent goals, changed local values under identical names, altered notation, stale imports and a failed request followed by a valid one. The comparator must detect deliberately substituted actions even when counts and final proofs agree.

Before timing, freeze revisions, hardware, worker counts, budgets, input identities, grouping policy, repeats, decision thresholds and comparison rules. Separate development fixtures from a disjoint authorized evaluation sample with representative singletons, repeated prefixes, difficult cases and failures. Keep reserved benchmarks and their derivatives out of development and timing. Keep protected rows and traces out of Git.

1. **Correctness first.** Compare every case with fresh reference replay and independently reconcile identities, reason codes, output commitments and ordered chains. Stop the affected arm on one false acceptance, unexplained mismatch or cross-case leak. Minimize the counterexample and rerun the full suite after repair.
2. **Measure paired runs.** Run the same workload at equal resources, alternating arm order. Include build and setup, indexing, grouping, import and prefix time, action execution, kernel checks, isolation, misses, retries, fallback, output and independent readback. Report cold and warm totals separately, with queue delay visible. Separate instrumented diagnostic cost from mandatory operational checks.
3. **Account for every input.** Report raw verdicts, fallback rate, final dispositions, distinct verified transitions per wall hour, CPU seconds per verified declaration, median and p95 latency, peak memory and uncertainty across paired runs. Show the fixed denominator and reconcile exact identities. Repeats and holds add no new supply.
4. **Decide separately.** Compare B against B0 and C against the best valid B arm. If setup, fallback or isolation erases the gain, retain the simpler path. A positive result supports a review against the applicable E-Fast criteria. Any production change needs a separate decision.

The first report should answer three questions. How much work can actually be shared? Which operations dominate after reuse? What evidence would let a restricted rule establish the exact original transition? A negative result on any of these questions is useful.
