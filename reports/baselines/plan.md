# Track B: competitive baselines (plan, 17 Dec 2026 21:05 CET)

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

## Note 17 Dec 21:45: NanoProof repository inspected (github.com/kripner/nanoproof, cloned to /tmp/lvr-spongn/ext)

- Pipeline: nanochat-based model, pretraining on Nemotron-CC-Math (~20B tokens), midtraining on Lean GitHub (~65M
  tokens), SFT on LeanTree (~260k Mathlib transitions), then MCTS RL with a policy and value head (AlphaProof
  pseudocode).
- README best: 52.7% MiniF2F-Valid at 512 simulations.
- Lean v4.27.0 via its own LeanTree server. Evaluation script: `scripts/prover_eval.py`.
- No weights download link in the README yet; to locate before E-reproduction.
- E-reproduction needs a separate Lean v4.27 + Mathlib environment, which is CPU work and can be done while the GPU
  is busy.
- T-reproduction (pretraining from scratch) is **not justified** now.
- HF Hub search (author kripner; query "nanoproof"): **no weights found** (17 Dec 21:50). E-reproduction is blocked until
  weights appear. T-reproduction (20B-token pretraining + RL, ~45 h × 8 GPUs per the paper) is out of budget without
  a specific reason.
- Next small-scale candidate: Braun's 4B policy + 2B value (code + HF models public); and BFS-Prover-V2-7B first.

## Note 17 Dec 23:25: whole-proof harness

- `scripts/wholeproof_eval.py`: vLLM pass@n on miniF2F in our toolchain.
- A proof is rejected if:
  - the theorem statement is changed;
  - it uses sorry, admit, native_decide or a new axiom;
  - the REPL check fails; or
  - the full-file `lake env lean` check fails.
- Generated tokens are recorded per problem as the inference budget.
- Goedel-Prover-V2-8B (Apache-2.0, Qwen3-8B base) is downloading.
  - Its card states Lean **4.9** (DeepSeek-Prover-V1.5 setup); we run 4.37-rc2.
  - Expect version-drift losses. They are reported as such, and the card's own number is not claimed as reproduced.
  - Card generation limit: 32k tokens. Our first run uses 16k, and truncations are counted.

## B1 progress (18 Dec 2026 04:03 CET)
- Adapter smoke (4 miniF2F Test problems, shared GPU): loads via vLLM (model max length 4096, read from config), best-first search runs, 1/4 solved and file-verified (mathd_numbertheory_185, one `simp` step). Fixes: max_len now taken from the model; spec needs "track": "full" (no tactic-class filter).
- Run `bfs_v2_7b_e32` launched: all 244 Test, k 8, temp 1.0, **32 expansions** (same as M4 v1), max_s 900 so the budget is expansion-bound, not clock-bound; one process (one vLLM instance fits). Wall-clock is recorded but not comparable while the GPU is shared with the P2 round-2 data search. Resumable; it is paused for the locked P2 test (GPU alone) and resumed afterwards.
- This is an **E (evaluation)** reproduction at a much smaller budget than the paper (paper: planner + large search). It gives the strongest available tactic-level policy under our search, at our budget. Budget curve (128/512 expansions) after.

## B1 result: BFS-Prover-V2-7B on miniF2F Test (recorded 18 Dec 2026 13:56 CET; run finished 18 Dec 09:31)

| method (miniF2F Test, 244, our Lean 4.37-rc2 toolchain, file-level verification) | verified | % |
|---|---|---|
| **BFS-Prover-V2-7B, best-first, k 8, 32 expansions** (E reproduction, reduced budget) | **127** | **52.0** |
| portfolio + grind (one shot, no learning; M4 16 Dec) | 93 | 38.1 |
| best own neural (5M char policy, M4) | 64 | 26.2 |
| paper: BFS-Prover-V2-7B alone, large tree-search budget | – | 82.4 |
| paper: with planner | – | ~95 |

- All 127 solved proofs verified. Median time for solved problems 5.2 s; no clock cuts (max_s 900 was never
  reached); 18 unsolved searches ended early with an empty frontier, the rest used all 32 expansions.
- Timing is not comparable (GPU shared with P2 round-2 data search and fine-tunes; the run finished before the
  locked P2 test started at 10:06, so that test's isolation was not affected).
- Gap to the paper (52.0 vs 82.4) is expected from the budget (32 expansions × 8 samples here vs a much larger search)
  and possibly the Lean/Mathlib version difference. It is the **strongest practical baseline so far** under our harness.
- Next for B1: budget curve (128 expansions) on the 117 unsolved; needs ~15–20 h single-process, so it is scheduled
  around track-C GPU needs rather than run now.

## B2 progress: Goedel-Prover-V2-8B whole-proof (recorded 18 Dec 2026 14:06 CET)
- Smoke (4 miniF2F Test problems, n 4): 3/4 verified at the first sample (aime_1983_p1, mathd_algebra_170,
  mathd_numbertheory_185); amc12a_2021_p8 failed with Lean errors. aime_1983_p1 is not solved by BFS-Prover at 32
  expansions: the two baselines are complementary.
- Full run `goedel8b_p8`: all 244 Test, pass@8, temp 1.0, top_p 0.95, max 16,384 new tokens, model-card prompt,
  file-level verification. E reproduction (paper: 84.6% pass@32 for the 8B). Budget recorded as generated tokens.

## B2 result: Goedel-Prover-V2-8B whole-proof pass@8 on miniF2F Test (18 Dec 2026 20:13 CET)
- **Setup.** `scripts/wholeproof_eval.py`; n 8, temperature 1.0, max 16,384 tokens, Goedel prompt, vLLM on 1× L40S. Every proof is checked by Lean (statement unchanged, no sorry, axiom check).
- **Result: 152/244 verified (62.3%).** Two statements fail to elaborate on our Lean v4.37.0-rc2. The paper reports 84.6% at pass@32 on its own Lean version, so our number is below it at a quarter of the samples.
- **Pass@k along the sample order:** 107 (k 1) / 133 (k 2) / 141 (k 4) / 152 (k 8).
- **Cost.** 9.5M generated tokens: about 6,900 per attempt, 39k per problem. About 6 h wall-clock, generation-bound (KV cache at 16k context). 10% of attempts hit the token limit.
- **Failure mix of non-verified attempts:** Lean error 693, forbidden constructs 61, statement changed 39, no code 29.

**Complementarity on miniF2F Test:**

| method | solved | cost |
|---|---|---|
| portfolio+grind | 93 | CPU only |
| BFS-Prover-V2-7B, best-first, 32 expansions × k 8 | 127 | ~1 GPU-h |
| **Goedel-Prover-V2-8B, whole proof, pass@8** | **152** | ~6 GPU-h |
| union of Goedel + BFS | 163 | |
| union of all three | 164 | |

- Goedel-only 36 (mathd 16, amc12a 6, aime 4, numbertheory 4); BFS-only 11; both 116.
- **B3 decision (strongest practical baseline per regime):**
  - **Whole proof:** Goedel-Prover-V2-8B (152; 62.3%).
  - **Step level:** BFS-Prover-V2-7B (127; 52.0%). It is ~6× cheaper in GPU time at our budgets and is the base for anything that needs per-step interaction.
  - Matched-compute comparison: the BFS budget curve (128 expansions on the 117 unsolved) is next on the GPU when it is free.
