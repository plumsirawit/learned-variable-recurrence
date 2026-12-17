# Track B: competitive baselines (plan, 17 Dec 2026 21:15 CET)

The goal is the strongest practical baseline on one L40S (46 GB), with each baseline labelled by reproduction type:
- **E (evaluation reproduction):** run a released checkpoint in our harness.
- **T (training reproduction):** retrain from the released recipe.
- **I (independent implementation):** our own code for the method.

Expensive components are reproduced only with a stated scientific reason.

## Evaluation sets and contamination

| set | size here | status for public checkpoints | status for our models |
|---|---|---|---|
| miniF2F-test (yangky11 Lean 4, elaborated in our toolchain) | 244 files, of which 242 elaborate | Widely used; possible indirect contamination (published proofs) | Held out |
| miniF2F-valid | 244 | Same | Held out; used for choices |
| Our Mathlib file-level test split (4,680) | 4,680 | **NOT held out**: all public checkpoints trained on Mathlib | Held out |
| ProofNet / PutnamBench / post-cutoff sets | to add | to audit per checkpoint | – |

Toolchain: our Lean is v4.37.0-rc2 with a newer Mathlib than any checkpoint saw. Elaboration failures are
reported as version drift. Name drift costs the checkpoints some accuracy, and this is stated next to each
number.

## Queue

1. **E: BFS-Prover-V2-7B** (step-level; Apache-2.0; prompt `{state}:::`).
   - Plugs into our best-first harness via `VLLMPolicy` (scripts/m4_search.py).
   - First run: miniF2F-valid/test at our frozen M4 budget (k 8, 32 expansions, 120 s).
   - Then a larger budget, reported as a budget curve (k ∈ {8, 32}, expansions ∈ {32, 128}).
   - Needs about 15 GB of VRAM plus KV cache, so it runs after P2's GPU phase, with search isolation.
2. **E: Goedel-Prover-V2-8B or Kimina-Prover-Distill** (whole-proof, pass@k): this needs a whole-proof harness
   (sample, then compile), which is simple. Long-CoT generation is expensive, so it is budgeted by tokens.
3. **E: ReProver (byt5-small)** as a small retrieval-augmented reference near our parameter scale.
4. **NanoProof** (1B, trained from scratch) if its code and weights are found. It is the natural comparator at our
   scale.
   - **T** only if it is cheap. The paper reports about 45 h × 8 GPUs for RL, so it is probably not.

## Reporting

- Report solved and verified counts, Wilson CIs, and the budget (expansions, Lean calls, GPU-seconds, generated
  tokens).
- Matched inference compute is used when comparing with our models.
- Every entry carries its E/T/I label and its contamination status.
