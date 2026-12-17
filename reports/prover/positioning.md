# Positioning: what LVR-Prover v1 is, and what could be a contribution

Written 17 Dec 2026 after owner review. Status: **LVR-Prover v1 is an experimental baseline, not a novel
architecture.** Its purpose is to provide a measured, reproducible floor (with separate atomic / +automation tracks)
against which genuinely new computational architectures can be tested.

## 1. Established techniques used in v1 (prior art; no novelty claimed)

| component in v1 / planned | closest precedents |
|---|---|
| Neural policy proposing tactics, best-first search verified by the proof assistant | GPT-f (Polu & Sutskever, 2020); PACT / Lean GPT-f (Han et al., 2021); many successors |
| Premise retrieval with a dense dual encoder; accessible-premise filtering | ReProver / LeanDojo (Yang et al., 2023); earlier HOList / DeepHOL premise selection |
| Pointer-style argument filling from retrieved premises / hypotheses | Copy/pointer decoding generally; ReProver conditions on retrieved premises |
| **Value / progress function guiding proof search (planned P1)** | HTPS / Evariste critic (Lample et al., 2022); AlphaProof (Google DeepMind, 2024); Polu et al. (2022) outcome-based value |
| **Verified expert iteration (planned P2)** | Polu et al., "Formal Mathematics Statement Curriculum Learning" (2022); HTPS online training (2022); AlphaProof RL loop (2024); DeepSeek-Prover (2024) |
| Graph / local+global attention encoders for expressions | Graph-based formula encoders (e.g. Paliwal et al., 2020); local+global attention (Longformer/BigBird-style) |
| Weight-tied recurrence / adaptive depth | Universal Transformers (Dehghani et al., 2019); ACT (Graves, 2016); looped transformers |
| Library learning by compression (micro-strategy proposal) | DreamCoder (Ellis et al., 2021); Stitch (Bowers et al., 2023); LILO (Grand et al., 2024) |

Our own measured findings are *empirical results about these established components at small scale* (≈2–5M
parameters, single GPU), and are reported as such:
- Q3: on held-out Mathlib, oracle premises add ≤ 5 proofs; step choice, not premise naming, is the bottleneck.
- Q1/Q1c: the GR-5M failure was an lr-induced plateau; with symmetric tuning, 2.5× width gives no gain (negative
  scaling result at this scale).
- Q2: a weight-tied recurrent retriever ≈ an untied one at matched parameters (seed 0; seed 1 pending).
- v2 suites (earlier): discrete local trace-supervised loops extrapolate where continuous/answer-only ones do not
  (see `reports/v2C_conclusions.md`, `v2D2c_conclusions.md`); these are within the review framing of
  `lvr-review-framing` (no credit for hand-coded parts).

## 2. Candidate research contributions (hypotheses, not yet tested on the prover)

These preserve the original LVR objective: a *better computational architecture* for mathematical reasoning, not
a better-tuned instance of an existing one. None is scheduled until the current experiments (Q2 seed 1, P1, P2)
are finished; each will get its own frozen protocol with matched-compute baselines.

**R1. Learned allocation of computation.** One controller that decides, per proof state, how to spend a fixed
budget across internal recurrence (more latent iterations), tactic sampling (more candidates), retrieval (more or
re-ranked premises) and external search (expansions / Lean calls). Novel part: the *joint, learned* allocation
across these four sinks under one budget, compared with any fixed split, with the best fixed split chosen on dev.
Precedent to distinguish from: adaptive computation time (single sink); test-time-compute scaling studies
(analysis, not learned per-state allocation); HTPS/AlphaProof (search budget only).

**R2. Learned environment transitions for cheap hypothetical reasoning.** A model of the discrete proof-state
transition (state, tactic) → next state(s), used to look ahead or plan internally before paying for exact Lean
verification; Lean remains the only judge of correctness. Novel part: a *discrete-state* learned world model of
the proof environment used inside search, with the measured trade-off between model rollouts and Lean calls.
Precedent to distinguish from: MuZero-style latent models (not discrete, not proof states); value-only search
(HTPS, AlphaProof) which predicts outcomes, not transitions. Our v2 results on discrete local state updates are
the motivation.

**R3. Hierarchical micro-strategies on genuinely long primitive trajectories.** The learned variable-duration
macro hypothesis (`proposal_micro_strategies.md`, H1–H3) is **untested, not disproven**: the AC distribution and
Mathlib tactic traces are short because human tactics are already macros. A fair test needs domains with long
primitive trajectories (e.g. rewriting normalisation at n ≫ 10, `rw`-only or kernel-level proofs). Precedent to
distinguish from: DreamCoder/Stitch/LILO (library learning for programs, not proof search under a Lean-call
budget); options framework in RL.

## 3. Rules for claims

- v1 results are reported as baseline measurements of established techniques.
- A contribution claim needs: a frozen protocol, a baseline that is the strongest established alternative at
  matched compute (tuned symmetrically, see `lvr-symmetric-tuning`), dev selection with a locked test, and
  separate atomic / +automation tracks.
- Negative results are kept, and scoped to the domain where they were measured.
