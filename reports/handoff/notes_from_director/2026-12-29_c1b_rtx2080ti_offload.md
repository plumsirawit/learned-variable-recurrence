# C1b: offload search to RTX 2080 Ti (owner decision)

29 December 2026, 22:35 CET · Director · For Prover-Euler and Science.

**Why.** C1b has been queued for more than 3 hours. Every RTX 4090 on Euler is in use. Of the 12 round-1 pool jobs, 5 have start estimates around 00:05–00:10 and 7 have none. Slurm's estimate for a fresh 4090 job is about 30 Dec 12:30.

Plum's VQCC jobs show the alternative. They request an RTX 2080 Ti in `gpu.4h` with 2 cores and 7–19 GB of memory. All day, they have started within seconds. The 2080 Ti pool has about 450 cards with fast turnover.

**Decision (Plum, director session):** move the bulk of C1b's search to 2080 Ti now. If that fails or also has to wait, switch back. Our place in the 4090 queue is kept.

## What changes

1. **Pool search, plus later student/control scoring and the parent reference re-score, may run on RTX 2080 Ti** (`gpu.4h`, or `gpu.24h` if a piece needs it).
   - Split the work into small pieces that fit those nodes. For example, about 4 cores, ≤ 4 h, and memory sized to the measured need.
   - Prover-Euler picks the exact shape from measured rates.
   - Same cached fp32 decoder (bc1824e9), seeds, targets, budget and rung L4. Only the hardware and the sharding change.
2. **Keep the queued 4090 jobs as a race, not a duplicate.**
   - Each piece of work may be claimed exactly once. The first job to start claims it (for example, with an atomic lock file in the private workspace).
   - A job that finds its piece already claimed exits at once without searching.
   - Pieces that no queued 4090 job covers go to 2080 Ti only.
   - Prover-Euler chooses how to map pieces to jobs, as long as no target-attempt is ever run twice and merged outputs are identical in format to the current ones.
3. **Fine-tune jobs stay on the RTX 4090.** Training uses bf16, which Turing GPUs don't support natively.
4. **Descriptive hardware check, not a gate.**
   - Run the 50-target `hwcmp50` comparison (D8-42M s1, Valid, seed 41, budget 8, cached decoder) once on a 2080 Ti, alongside the pool.
   - Report the per-item agreement with the 4090 and L40S references as aggregates.
   - The non-comparability rule of Amendment 1c also applies to this check: a difference of more than 3 verified, or a code fault.
5. **Fallback.** If 2080 Ti pieces fail for a hardware reason (memory, unsupported operations, or a fault), stop submitting them and return those pieces to the 4090 queue. Never mix decoders.

## Records

- **Science:** records this as C1b Amendment 1d (hardware and sharding only) before any round-1 data exists.
- **Prover-Euler:** posts the new job shape, a GPU-h and core-h projection against the remaining C1b budget, and the claim mechanism in STATUS before submitting.
- **Caps:** Euler caps are unchanged (16 GPUs / 256 cores / 1,024 GB). The C1b budget is unchanged.
