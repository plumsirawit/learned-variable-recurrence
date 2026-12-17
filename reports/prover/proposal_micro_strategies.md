# Proposal: learned variable-duration micro-strategies (macro-actions) for LVR-Prover

Draft 15 Dec 17:45; section 1 updated 16 Dec 19:45 with the M4 v1 and Q3 results. Nothing here is run yet. Per the week plan,
this is the proposal after the v1 baseline. The scale-up to 20M/50M stays deferred.

## 1. What the v1 evidence says

1. **Long atomic proofs are learnable, and EI extends them** (stages 1–2, AC domain).
   - Verified EI lifts n ≥ 7 greedy solve from 9–66% to 48–93% on competent seeds, with 0 Lean rejects in
     583k proofs.
   - Every decision is still one primitive rewrite, so proofs at n10 take about 20 decisions. Most failures are
     long-horizon drift: the opt-length gap grows with n.
2. **On Mathlib, hand-written macros carry almost all success.**
   - The one-shot automation portfolio solves 148/4,680; `aesop` alone accounts for 102. The atomic one-shot
     solves 10.
   - Our atomic-track policy reaches 22 (v0), and its search ends after ~2–3 expansions because almost every
     sampled atomic step fails.
   - Automation tactics are human-designed, variable-duration programs. Under the review's framing, a learned
     system gets no credit for them.
3. **Premise naming is not the main bottleneck; step choice is** (M4 v1 + Q3, q3_protocol.md).
   - v1 atomic k8: 18 with retrieved premises, 17 without premises.
   - Oracle (gold) premises: 21 char-level, 24 pointer. Pointer copying of names: 19, against char-level 18. No difference is significant (McNemar p ≥ 0.38).
   - Oracle premises halve the premise-name NLL, but the policy still rarely proposes a premise-using step that closes a goal.
   - Macros do not replace premise selection, but they target the part that actually limits the atomic track: choosing a productive multi-step decomposition.

## 2. Hypothesis

A policy that can choose, as one decision, a *learned* macro, i.e. a parameterised sequence of atomic steps with
learned slots and termination, will:

- **H1:** solve more theorems than the atomic-only policy, at equal Lean-call budget, on the atomic track. Macros
  are built only from atomic tactics, so the track stays automation-free.
- **H2:** need fewer decisions per proof. Effective horizon goes down; credit assignment is easier.
- **H3:** improve across rounds of library learning (mine → train → verified EI → re-mine) more than a
  no-re-mining control.

## 3. Method

1. **Macro discovery by compression, not hand design.**
   - Atomic tactic sequences from verified proofs: Mathlib traces (train split), EI proofs and AC proofs.
   - Arguments are abstracted to slots: premise names, hypotheses, positions.
   - Sub-sequences are chosen by an MDL / BPE-style criterion (cf. DreamCoder, Stitch, LILO), keeping templates
     that most shorten the corpus.
   - Variable duration comes from two kinds of template:
     - fixed-length sequences, e.g. `ext; rw [_]; rfl`;
     - **loop templates**, i.e. a step repeated until the goal stops changing, e.g. "re-associate right until
       normal form".
     For loops, termination is learned: a stop head, or the environment signal "no progress".
2. **Policy.**
   - Same encoder and decoding as v1.
   - The action vocabulary is extended with macro tokens; slots are filled by the decoder, pointing to retrieved
     premises and local hypotheses.
   - Execution happens in the REPL step by step, so every primitive step is checked by Lean and counted against
     the budget.
   - A macro that fails mid-way returns its failure point as a new search node; no work is lost.
3. **Training.**
   - Supervised on the traces rewritten with the macro library (segmentation by the compressor).
   - Then verified EI, as in stage 2.
   - Library re-mining every EI round (H3).

## 4. Evaluation (matched and preregistered before runs)

- **Tracks:** atomic (primary; macros of atomic steps only) and +automation (macros may be chosen alongside
  `simp` etc.).
- **Budget:** equal primitive Lean calls and wall time. Macro steps count individually.
- **Controls:**
  - atomic-only policy, same data and compute;
  - **random macros** with the same length distribution, which tests whether the compression matters;
  - **frequency-only n-grams** without MDL;
  - **no re-mining** (fixed library), for H3.
- **Benchmarks:** the Mathlib held-out test (4,680) and miniF2F Test (242 elaborated). The AC domain serves only
  as a fast pipeline check of loop templates.
- **Report:**
  - verified counts with file-level verification;
  - decisions and primitive calls per proof;
  - library size and the macros actually used, with examples. This keeps the result interpretable.

## 5. Risks and the honest prior

- Atomic-track signal on Mathlib is tiny (≈ 0.5%), so EI there has little to bootstrap from. Mining from human
  traces is the main source at first.
- If v1 premises do not raise atomic validity, macros alone are unlikely to help. Then the next step is premise
  selection and argument filling, and this proposal waits.
- Loop templates can hide search inside the environment. Every primitive call is counted to keep the comparison
  fair.

## 6. Cost

- About 1–1.5 days of engineering: miner, segmentation, REPL macro executor, policy vocabulary.
- 5M models, GPU hours as for v1.
- No new external models or teachers.

## 7. AC feasibility check (17 Dec 15:00, `scripts/macro_mine_ac.py`, CPU, 6.5 min)

Question: do BFS-optimal AC proofs contain reusable multi-step patterns that a macro library could compress?
6,000 training-distribution proofs (n 4–6, d 2–6), random tie-breaking among optimal moves. Steps are encoded
relative to the previous step's node (up k, then down path). 32 BPE merges.

| | steps | decisions with library | decisions/step | steps inside macros |
|---|---|---|---|---|
| train distribution | 24,000 | 18,309 | 0.76 | 47% |
| n≥7 eval cells (1,000 proofs) | 4,800 | 4,182 | **0.87** | 26% |

- The library is almost all **length-2 pairs**, e.g. `comm ; assocR@parent`, `assocR ; comm@same`. There are
  **no loop-like templates**. Proofs here are short (d ≤ 10), so there is nothing to iterate.
- At best, the library saves 13% of decisions on the harder cells. Our failures there are wrong choices among
  ~3(n−1) moves, not long horizons.
- **Decision:** the current AC distribution (d ≤ 10) is too short-horizon to test H2 or loop templates. A macro pilot here would at most
  give a small pipeline check, so the full AC pilot is **not run**. The micro-strategy test should use domains with
  long, repetitive proofs (e.g. Mathlib `rw`/`simp only` chains, or a synthetic normalisation domain with
  n ≫ 10, where right-combing is a real loop). This will be a separate frozen proposal.

## 8. Mathlib feasibility check (17 Dec 16:00, `scripts/macro_mine_mathlib.py`, CPU, 40 s; `macro_mathlib.json`)

Proof = the ordered tactic records of one declaration. Token = tactic head plus its class, with arguments
abstracted. 64 BPE merges are learned on train and applied to dev.

| split | proofs | median length | p90 length | decisions/step | steps in macros | steps in runs of ≥3 equal heads |
|---|---|---|---|---|---|---|
| dev, all | 6,801 | 2 | 10 | 0.75 | 48% | 6.3% |
| dev, atomic-only proofs | 2,229 | 2 | 5 | 0.67 | 62% | 3.3% |

- The top macros are generic head pairs (`rw ; exact`, `simp ; simp`, `ext ; simp`, `have ; have`). They save
  head decisions, but **not the argument decisions**: which lemma to rewrite with, which term to supply.
  Q3 found that this is the hard part.
- Loop-like structure is rare: 3–6% of steps are in runs of ≥ 3 equal heads. Atomic-only proofs are short
  (median 2, p90 5).
- **Conclusion (domain-scoped):** in the AC domain and in Mathlib *tactic* traces, proofs are short at the level
  our prover operates, so these two testbeds cannot exercise the hypothesis. This is a statement about the
  testbeds, **not evidence against hierarchical micro-strategies**. In these domains, step and argument choice
  limits the prover, not horizon.

**Status note (17 Dec 16:40, after owner review).** H1–H3 are **untested, not disproven**. Tactic-level Mathlib
traces are short because human tactics are already macro-steps: `simp`, `rw [a, b, c]` and `omega` each hide many
primitive rewrites. A fair test needs domains whose *primitive* proof trajectories are genuinely long, for example
term-rewriting normalisation at n ≫ 10, kernel-level or `rw`-only proofs with each rewrite a primitive, or
long-horizon synthetic algebra. It is listed as candidate direction R3 in `positioning.md` and is not scheduled
until the current experiments finish.
