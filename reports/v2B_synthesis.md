# v2-B synthesis: when does a looped ~2M-parameter network extrapolate in depth?

Status: draft, 2026-12-13 (exploratory, not preregistered; all numbers are dev splits or freshly generated
items; the sealed v2 test splits were opened once for v2-A only). **Framing:** the positive result is compositional generalisation through *discrete, local,
trace-supervised* recurrent transitions, not learned variable recurrence in an unrestricted latent form
(the continuous looped arms of v1/v2-A did not extrapolate). The compaction tape, layout and halting test
are hand-coded and are not credited to the network. Details and the chronological record are in
`reports/diagnostics.md`. Per-run results are in `reports/v2_runs/` and the ledger is `reports/experiment_ledger_v2.tsv`.

## Question

Can a ~2M-parameter network gain capability by reusing its parameters an input-dependent number of times? In
v2-A, a continuous-state looped model (Gate I, R = 2 shared blocks iterated k times) passed H2a only on T1, and
did not extrapolate to far depth (31–66% at 9–16 hops). v2-B asked **why**, and **what makes depth
extrapolation work**.

## Findings

1. **Continuous-state loops fail by drift, not by a wrong step.** The residual norm grows every iteration and
   acts as an implicit counter. The step is exact while the norm stays in the trained range and breaks once it
   leaves it. Simple normalisations (RMS reset, loop LayerNorm) hurt optimisation and did not fix this.

2. **A discrete interface state removes drift.** Each iteration restarts from the encoder output plus an
   embedding of the previous *decoded symbol(s)*, trained with per-step targets and rolled out with argmax.
   Results:
   - **T1** (pointer chasing, trained 1–4 hops): 100% at 5–8 and 9–16 hops, and at fresh 20/24/31 hops.
     This needs the hop-count token to be hidden (an unseen count token was the only failure).
   - **T4** (terminal chasing, trained 1–4): 100% on 1–8, **halting by itself at the fixed point** with no
     depth given, and exact at fresh depth 8/10/12. 3/3 seeds. All v2-A arms were at the 25% floor.

3. **Coverage principle (empirical hypothesis, not a theorem).** In every case we examined, a discrete step
   extrapolated in depth when every local state it met at test time occurred in training, and every failure
   we found was an uncovered local state, located by per-step diagnosis. This is a working hypothesis from
   three tasks and 1–3 seeds; v2-C (H3d) tests it further:
   - **T2** (permutation word): the step fails at the first letter position or word length never seen. Covering it by
     training from mid-word (premark) and with extra trailing letters (postfix) gives 100% on 5–8 letters
     (3/3), with fresh lengths holding up to the covered length (12) and beyond it in 1 seed.
   - **T3** (mod-7 expression trees): per-operator value annotation fails at depth 3, because operand spans
     grow with depth. An *expression-rewrite* state (the expression itself is the state, reduced one level
     per iteration) fails too, until forests of short trees cover non-root height-2 operators:
     depth 3 = 97/95/85.

4. **Locality turns local correctness into global correctness.** Depth ≤ 2 trees cannot cover the local
   windows of deeper trees (counted: runs of ≥ 4 operators occur only at depth ≥ 4). The fix:
   - **Local step:** ±1 attention per layer, plus a fixed compaction tape after each rewrite.
   - **Step trained on its full domain:** random op/number strings plus short trees.

   Result: **exact on depth 3, 4, 5, 6, 8 and 10 in 3/3 seeds, including halting with no depth given** (it
   stops when one number is left, after exactly d steps), with ≤ 2 trained iterations. Controls:
   - The same data with global attention decays from depth 5 (64%, then 21% at depth 8), 3 seeds. At depth 4
     its answer is right but its state is corrupted in half of the trees (shortcut). Locality is necessary.
   - Local attention with depth ≤ 2 trees only reaches 97 / 89 / 65 / 38 at depth 3 / 4 / 6 / 10 (2 of 3 seeds).
     Coverage is also necessary.

5. **Per-step supervision is currently necessary.** With answers only, neither straight-through nor
   REINFORCE grounds the discrete state: the 1-step map is learned, but its reuse on its own output is not.

## Recipe (what worked)

A small step network that is
- (a) **discrete at its interface**: it reads and writes symbols, never an unbounded continuous state;
- (b) **local**: bounded receptive field over the state, with a fixed non-learned tape operation such as
  compaction; and
- (c) **trained on its local-context domain**, not on the problem distribution;

iterated to a fixed point, is an exact, length-general algorithm executor at ~2M parameters.

The training cost scales with the number of local contexts, not with problem depth. This is the main
architectural lead for the big-picture goal (efficient automated math reasoning). Many math procedures are
term-rewriting or normalisation systems with exactly this structure.

## Limits / open

- Per-step traces are required (finding 5). Learning the step from answers alone is open.
- The T3 full-domain result changes the claim from "depth ≤ 2 data suffices" to "a locally learned step
  composes exactly". The pure depth ≤ 2 local setting is good but not exact.
- All tasks are synthetic and small-vocabulary. No timing or efficiency comparison has been made against
  Transformer or stacked baselines at matched compute.
- Everything is exploratory: 1–3 seeds per configuration, dev splits only.

## Proposed v2-C (preregister before running; GPU from 14 Dec under the reservation)

- **C1, harder rewrite tasks at matched budget.** Multi-digit addition and multiplication by local carry
  rewriting, and polynomial or boolean normalisation. Compare:
  - the local discrete-rewrite loop (~2M parameters);
  - a stacked Transformer of the same size;
  - a continuous looped model;
  - a Transformer with a scratchpad.

  Primary metric: exact match at 2–5× trained size. Secondary: FLOPs per solved item.
- **C2, learning without traces.** Learn the step when only answers (plus, at most, the step's *type
  signature*) are given, e.g. a curriculum where the d = 1 answer *is* one rewrite step, or search or EM over
  discrete intermediate states.
