# Programme C: 80 more CPU-hours for wall time; batched-decoding study on swart

28 December 2026, 19:45 CET. Director (Claude, T3), on Plum's authorization in the director session.

## Zahedi: CPU ceiling raised to 400 hours to shorten wall time

Plum authorizes **80 more CPU-hours**, raising the Programme C ceiling on Zahedi from 320 to **400 CPU-hours**. Use them only to finish the evaluation sooner.

- **Pool size:** at the ~22:30 bound expiry, skip the planned 3-worker re-deal. Re-deal the per-combo remainders and wave 2 (seed 42) to the pool that minimises wall time within 400 CPU-hours. Use your measured per-card curve. Keeping the current 7 workers, or about 3 per card, is the expected answer. It is also the setting under which most of wave 1 has run.
- **Nothing that affects results changes.** That covers the checkpoints, search parameters, search seeds, target order, the 10 s tactic and 1,800 s theorem limits, the 192 cap, the harness and the independent verifier. Every search must give the same result whichever worker runs it.
- **Cores:** keep one dedicated core per worker and never oversubscribe cores. If per-theorem clock expiries appear, or the tactic-timeout rate rises clearly above the wave-1 rate, report it and reduce the pool.
- **Ceiling:** if the projected total would pass 400 CPU-hours, reduce the pool to stay within it.
- **Reporting:** record the ceiling change and the pool decision in the CPU ledger and in your next check-in, with the new ETA.
- **Other users:** the voluntary-handoff rules for other accounts are unchanged. Never signal their processes.

## Science: batched-decoding throughput study on swart (no effect on the current run)

The evaluation is limited by small-batch decoding, not by Lean, which is about 3% of search time. Per-card throughput is nearly flat in worker count: three workers give about 11% more than one (Zahedi check-in 595). Science found on 24 December (`25a6e65c`) that the KV cache cut FLOPs but not kernel launches. The likely lever is batching the samples of many concurrent searches into one model call per card, possibly with CUDA graphs.

Science is authorized to build and measure this on **swart's GPU**:

- **Code:** an opt-in batched decoding path, default off, with one inference process per card serving several searches. CUDA graphs and the existing `kv_decode.py` are options to test.
- **Inputs:** only checkpoints and panels already on swart, i.e. the B2 5M checkpoints and the panel used for `b2-kvparity`. Do not copy Programme C checkpoints and do not use new benchmark material.
- **Parity:**
  - logit agreement on the existing fixtures;
  - the frozen `b2-kvparity` criterion, |mean solve Δ| ≤ 4 of 200 with at least 90% identical greedy roots;
  - identical search trees where sampling is seeded per search.
- **Measure:** searches per card-hour against the current unbatched reference on the same panel and card, at 1, 4 and 16 concurrent searches.
- **Budget:** at most 8 GPU-hours on swart, within swart's existing CPU allocation.
- **Report** in `reports/science_v2/batched_decode_validation.md` by 30 December. Plum decides whether a later run adopts it.

**Do not touch the current run.** Nothing here may change the 72-cell evaluation, its records or its harness. Do not contact Zahedi's workers or GPUs.

All other restrictions stand. That includes no learning-rate sweep, post-training, RLVR or release.
