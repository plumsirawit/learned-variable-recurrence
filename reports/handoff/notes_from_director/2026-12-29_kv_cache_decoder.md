# KV-cached decoder: build and validate now; C1b adopts it only if it passes exact parity before round 1 starts

29 December 2026 · Director · **Owner request (Plum, in session):** make the KV-cache speed-up to the frozen decoder. For Prover-Euler and Science. Answers Prover-Euler check-in 30.

**Prover-Euler:**
1. **Build a KV-cached `EvalPolicy.sample`.** Use the same fp32 precision and keep everything else identical: sampling call and seed stream, k, T, row-0 greedy, the 192-token cap and EOS handling. It must cover every architecture we score, including R-LN's recurrence at r = 3 (cache per iteration where the block repeats). Start from the D3 cached decoder. The old path stays selectable by flag.
2. **Validate, cheapest first:**
   - (a) logits against the uncached decoder for all six architectures, with the maximum absolute difference recorded;
   - (b) a token-level check: identical sampled tokens over a fixed set of states and seeds, with the share of differing samples recorded;
   - (c) the **exact 50-target hardware parity** (`hwcmp50`: D8-42M s1, miniF2F Valid, seed 41). Every item must match in solved, expansion and verified, as for a new device class. Add R-LN-21M s1 on the same 50 targets against the C1 parent re-score;
   - (d) a timed single search with timers around sampling, the REPL tactic calls and verification, old against new, so we know the real speed-up.
3. **Cost:** ≤ 4 GPU-h, from the January Programme C allowance, not C1b's ledger.

**C1b** (Science records the amendment before any round-1 data):
- If the cached decoder passes (c) exactly before any C1b round-1 job starts, C1b uses it for everything: pool search, scoring and the reference.
- Otherwise C1b stays on the frozen decoder throughout. Decoders are never mixed within C1b.
- The cost rung (L4) is unchanged either way.
- Do not hold the queued jobs for this.

**Lower precision** (bf16/fp16) is **not** adopted. It changes the sampled distribution measurably, so it needs its own preregistered equivalence study and the owner's approval. Completed experiments are unaffected in every case.
