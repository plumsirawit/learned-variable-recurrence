# Open-weight calibration pilot: policy-wrapper design (draft, before the driver bundle)

Frozen protocol: director note de5fdff7 §3. This file covers only the policy wrapper. Every other harness component (S3 best-first, 8 expansions, k = 8, the 10 s / 1,800 s limits, prefix states, the verifier and per-theorem seeds) comes unchanged from Zahedi's driver bundle.

## Wrapper contract
- **Input:** the goal-state string that the harness already renders.
- **Prompt:** the model card's format, `"{state}:::"`. Raw text, with no chat template, as in the card's example.
- **Sampling:** k = 8 samples per expansion.
  - **Temperature:** the card recommends none, so the rule's default of 1.0 applies, unless `generation_config.json` sets one; the value used will be recorded.
  - **Seed:** derived from the harness's per-theorem seed.
- **Output:** the text after the first `:::`, stripped at EOS. The card states that the model echoes the state; with `generate` we decode only the new tokens.
- **Score:** the sum of token log-probabilities of each tactic. Its use for best-first priority follows the harness unchanged, whatever score type it consumes.
- **Generation limit:** the model's own maximum, recorded. `generation_config.json` at `533d59fc` sets `max_new_tokens = 2048` (tokens, not characters) with `eos_token_id` 151643 and no temperature; the context window is 4,096 tokens. Plan: `max_new_tokens = min(2048, 4096 − prompt tokens)`.
  - The card gives no value.
  - Candidates: `generation_config.json` once downloaded, otherwise the authors' code (github.com/ByteDance-Seed/BFS-Prover-V2), otherwise the context remaining after the prompt.
  - Our 192-character cap does **not** apply (de5fdff7).
- **Serving:** HF transformers in bf16 on one RTX 4090 (15.2 GB of weights) with batched `num_return_sequences=8`. A single GPU-resident policy serves many CPU-side search workers through the harness's existing policy interface.

## Open question for the director / Science (does not block preparation)
- **State truncation.** Our encoder sees the last 1,200 characters of the rendered goal. The question is whether that truncation belongs to the harness (and so stays) or to our encoder (and so is lifted for the 7B model, like the 192 cap). Proposal: lift it, use the full rendered state up to the model's context length, and record the count of truncated states either way. **Director decision (29 Dec): lifted.** Give the full goal up to the model's own context limit (4,096 tokens minus the generation budget) and record the limit used.

## Budget plan
- **Panel:** miniF2F Valid, 244 problems, seed 41.
- **Wall clock:** ≤ 4 h, so searches run in parallel. Lean CPU workers on CPU nodes would be the cleanest, but the policy latency then crosses nodes, so the plan follows whatever topology the bundle's driver uses.
- **GPUs:** 1–2 RTX 4090, only those C1 leaves free within the 8-GPU cap. Expected ≪ 30 GPU-h.
- **PutnamBench sample (optional):** skipped unless a Lean 4.33.1 / Mathlib `0df444a3` environment already exists here. It does not exist at present, and none is built for this pilot.
