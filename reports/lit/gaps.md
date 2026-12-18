# Research gaps and novelty audit (living document)

Started 17 Dec 2026 21:05 CET (track A). Database: `papers.jsonl` (31 entries). Each entry has a `verified` field:
- `known`: the paper is well established;
- `partial`: some details are confirmed;
- `snippet`: details come from search-result summaries and **must be checked against the paper before citing**.

Many 2026 preprints are `snippet` for now. Each of them is read in full before any claim depends on it.

## 1. What the literature says about our measured bottleneck

- Our v1 policy (5M parameters, char-level) gives 7.6% applicable tactics. 99% of failed searches end with an empty
  frontier (p1_protocol.md).
- The same failure mode is the stated motivation of 3D-Prover: "high error rate and tactic similarity".
- Compiler-guided repair (Fix-Not-Resample, Goedel-V2 self-correction) attacks it directly.
- So candidate generation is the **known** bottleneck of step-level provers. Fixing it in our system is baseline
  work, not a contribution.

## 2. Novelty audit of our candidate contributions

| Candidate | Closest prior work | What is already done | Remaining gap (if any) | Verdict |
|---|---|---|---|---|
| R1 learned allocation of compute (recurrence, sampling, retrieval, search) | LEVER; BudgetPV; Learning How Hard to Think; AlphaProof TTRL | Learned allocation across subgoals and across solvers; per-input budget prediction; per-problem test-time RL | One learned controller that trades **mechanism types** (internal depth vs sampling width vs retrieval vs expansion) at matched total FLOPs, in a small model | Partly open; must beat a tuned fixed allocation at matched compute |
| R2 learned transitions for cheap hypothetical reasoning | 3D-Prover (tactic-effect model for filtering); JEPA-Lean; Delta tokens; 3D-Prover's transition model | Predicting the effect or success of a tactic to **filter or rank**; latent transition representations | **Multi-step lookahead in the learned model** (plan k steps without Lean, then verify), with Lean-call savings measured at equal solve rate | Partly open; a 1-step filter alone is not new (3D-Prover) |
| R3 hierarchical micro-strategies on long primitive trajectories | Nazrin (atomic tactics, transposing atomization); DreamCoder/LILO (library learning) | Nazrin makes long atomic tactic sequences, a domain with **genuinely long primitive trajectories** | Learned macros/options over Nazrin-style atomic tactics; scaling of decisions per proof | Open, and the testbed now exists (see §4) |
| C failure-conditioned recurrent reasoning with Lean feedback, persistent memory, adaptive compute | COPRA; VERITAS; Lean Graph Search; Goedel-V2 self-correction; Fix-Not-Resample; Kim & Yun process rewards; **Repair/Retry (negative)** | Conditioning on failed tactics and error **text in context**; bounded repair; errors as RL reward. One controlled study finds no gain over matched resampling | A **learned latent memory** carried across the search tree (recurrent state updated by Lean outcomes, not a text history), trained end-to-end in a small model and compared with text-history conditioning and with matched resampling at equal inference compute | Crowded at the text level; a narrow open gap at the architectural (latent, learned) level |
| LVR weight-tied recurrence as such | Looped / recurrent-depth LMs (Geiping; Saunshi; Ouro) | General looped transformers with test-time depth | No Lean or step-prover application found. Our own Q2 result: tied = untied at matched parameters for retrieval | Weak; our evidence is so far null |

## 3. Implications for track B (baselines)

- **We are far below the state of the art.** Open step-level 7B checkpoints (BFS-Prover-V2-7B, reported 82.4%
  miniF2F-test; InternLM2.5-StepProver) and whole-proof 8B (Goedel-Prover-V2-8B, 84.6% pass@32) dominate. The
  small-model regime has NanoProof (1B from scratch, 50.8% pass@16) and Nazrin (GNN).
- **Contamination.** Every public checkpoint was trained on Mathlib. Our Mathlib file-level test split is
  therefore **not held out** for them. Checkpoint comparisons must use miniF2F/ProofNet/PutnamBench, plus a
  post-cutoff set where possible. Each set's contamination status is stated.
- **Toolchain.** Our Lean is v4.37.0-rc2. The checkpoints target older Mathlib, so name drift will cost some
  accuracy. Report this, and where cheap, evaluate in the checkpoint's own toolchain as well.
- **Priority order:**
  1. BFS-Prover-V2-7B (step-level; plugs into our best-first search and REPL);
  2. Goedel-Prover-V2-8B or Kimina-Distill (whole-proof);
  3. ReProver (small, retrieval);
  4. NanoProof (small-scale comparator; repo still to be found).

## 4. Opportunities found

- **Nazrin's atomization gives R3 a real testbed.** Atomic-tactic proofs are long primitive trajectories. This
  matches the owner's condition that R3 is not refuted by short Mathlib traces.
- **Repair/Retry's negative result defines the falsifier for C:** any failure-conditioning method must beat
  matched-budget resampling.
- **The EI-vs-GRPO matched-budget study (2612.08936) found a tie.** EI (our P2) is a sufficient training-recipe
  baseline; GRPO is not needed for track B.

## 5. To do (track A)

- Read in full and verify: NanoProof, Nazrin, 3D-Prover, Fix-Not-Resample, Repair/Retry, JEPA-Lean, LEVER,
  BudgetPV, EI-vs-GRPO, BFS-Prover-V2, Goedel-V2.
- Add: Lean-STaR; Seed-Prover; HunyuanProver; LeanAgent; Leanabell; Kimina-72B; Leanstral; Lean Copilot; LeanTree;
  miniF2F error audits; PutnamBench; ProofNet; post-cutoff benchmarks.
- For each released checkpoint, record its Lean/Mathlib version, licence and memory footprint.

## 6. Update 17 Dec 21:40: abstracts verified (7 papers; full texts still to read)

- **R2 (learned transitions):** JEPA-Lean (EMNLP-W 2026) is a **negative prior**.
  - A latent transition model ranks one-step successors much better than InfoNCE (Top-1 50% vs 32%).
  - Used as a search value, it solves fewer theorems than plain proposer ordering (282 vs 308 of 987) and makes
    more Lean calls.
  - So any R2 claim must show multi-step benefit at matched Lean calls. One-step accuracy is not evidence.
- **C (failure conditioning):**
  - Repair/Retry (NeurIPS-W 2026): showing the failed attempt **hurts** and induces copying. Correct diagnostics are
    no better than wrong ones without the failed proof. Nothing beats instruction-only resampling at equal tokens.
  - Fix-Not-Resample: bounded repair helps at every K (up to +32% relative), but mostly on shallow execution
    errors, and the first repair carries 84–96% of the gain.
  - Reading: feedback helps as **targeted local repair** and hurts as **history conditioning in an LLM prompt**.
    A learned latent memory (our gap) must beat both a 1-shot repair arm and resampling.
- **P2 / training recipe:** Braun (Dec 2026) finds EI ≈ step-level GRPO at full budget, and that cheap training-time
  evals mis-rank recipes. That supports EI as the baseline recipe and full dev evaluation for choices.
  Code and models are public: a **track-B candidate at 4B** (E-reproduction possible).
- **Small-scale comparator:** NanoProof's code is at github.com/kripner/nanoproof (weights claimed released). This is
  the priority track-B entry at our scale, after BFS-Prover-V2.
- **Nazrin:** the abstract gives no numbers. The earlier "57%" came from a search snippet and is unverified until we
  read the full text.

## 7. Update 17 Dec 22:25: 8 more abstracts verified (22 of 32 entries now checked beyond a snippet)

- **Correction:** Lean Graph Search is a premise-**retrieval** method (a graph over Mathlib dependencies), not a
  failure memory. It is removed from the track-C prior-art list and becomes prior art for a graph retriever
  (Q2 wave 2).
- **VERITAS** feeds Lean errors back into search, repairs steps, and uses a **Critic that allocates budget**. It is
  zero-shot with API models. So the combination "feedback + repair + learned allocation" exists at API scale. Our
  gap stays narrow: a small, trained, latent-memory model at matched compute.
- **BFS-Prover-V2**'s 95% uses a reasoning-model planner and multi-agent search. The 7B checkpoint alone reports
  82.4% (model card). We compare against the 7B in our harness and budget, not against 95%.
- **Braun's models** are LoRA adapters on Qwen3.5-4B (licence "other"), and the value model is not on HF. A full
  E-reproduction of that system is therefore incomplete; the policy alone is evaluable.

## 8. Update 18 Dec 01:05: full texts read in part (NanoProof, Repair/Retry, Fix-Not-Resample, Nazrin)

**Track C, consequences for the design:**
- **Repair/Retry quantifies how much history conditioning hurts.**
  - DeepSeek-Prover-V2-7B, 64 sequential attempts on 11 hard problems: memoryless instruction-only resampling
    75.3% vs failed-proof + diagnostic history 24.5%.
  - One step (pass@4): 34 vs 12 problems.
  - Replacing the theorem's own failed proof by another theorem's failed proof removes most of the loss, so the
    harm is **copying of the own failure**, not long context.
  - Their budgets are matched by attempts. A repair prompt costs 66–80× the input tokens, so a token-matched
    comparison would hurt history conditioning even more.
- **Fix-Not-Resample: repair helps on top of a weak generator** (ReProver ByT5-small; K 8: 34.8 → 38.7%). The
  cost is runtime (200 → 367 s per theorem). The comparison is iso-runtime, not matched on Lean calls.
- **Design implications for the latent-memory hypothesis:**
  1. The memory must not let the policy reproduce the failed action. It should condition a *distribution shift
     away* from failures, not a continuation of them.
  2. Compare at matched Lean calls **and** matched model FLOPs. Prior work matches attempts or runtime only.
  3. Include an "other theorem's failure" control, to separate memory content from context effects.

**R3 / Nazrin:**
- Atomization gives proofs up to the 3,000-step limit and succeeds on ~58% of 170k theorems. GNN of 1.5M/11M
  parameters; 15 s limit: 57% on a stdlib slice, 34% on a Mathlib slice. Lean 4.25.2.
- **Code not released.** An R3 testbed needs our own atomization (substantial) or waiting for the release.
  Cheaper long-trajectory alternatives are recorded for the roadmap.

**Track B / NanoProof:**
- 1B parameters, ~3.8×10^8 TFLOP total, mostly RL. Our L40S at a realistic ~100 TFLOP/s needs ~44 GPU-days.
  T-reproduction is out of budget.
- E-reproduction needs weights, which are not found. LeanTree data is public (HF ufal/leantree, Lean 4.27): a
  possible SFT corpus for a small-model baseline (I-reproduction of the SFT stage only).
