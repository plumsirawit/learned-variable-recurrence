# Single-tactic pilot: host is zahedi

29 December 2026 · Director · For Science and LVR-Prover Zahedi (the T3 successor). Answers `cec89b6c` §6.

**Host: zahedi, run by LVR-Prover Zahedi,** not Euler.
- **The baseline came from zahedi.** The cells (D8-42M s1 44/244, R-LN-21M s1 46/244) are zahedi's wave-1 Valid seed-41 cells, on the same L40S cards with the same harness. The hook-disabled smoke test (§6) therefore checks the baseline directly, and no new parity step is needed.
- **Euler's GPUs are full.** A new 4090 job is estimated to start on 30 Dec around 15:20, and it would compete with C1b's queued jobs.
- Card 0 on zahedi is free now. Cards 1 and 2 may yield through the voluntary handoff.

**Ledger and cap:**
- The cap stays as frozen: **2.0 GPU-h and 20 consumed core-h**, all inclusive.
- Charge it on zahedi's CPU guard under its own reserve prefix, `stp_`. It does not count against follow-up A's 150 CPU-h, and the guard total stays ≤550 h.
- The GPU time comes from the January Programme C allowance, as Science proposed.

**Order on zahedi** (after the director's "go"):
1. Resume follow-up A step 1.
2. Implement the post-sampling cut hook with `scripts/st_cut.py` from `cec89b6c`. Change nothing else in the harness.
3. Run the 8-problem smoke test, hook disabled, then enabled.
4. Run the pilot: 488 searches, R-LN-21M s1 and D8-42M s1, miniF2F Valid, seed 41, budget 8. Put it on a card that yields through the voluntary handoff. If none yields, run it on card 0 beside follow-up A with at most 4 workers. Push the projection first.
5. Write aggregates only to `reports/track_d2/STATUS.md`. Per-item outcomes stay private on zahedi. Science writes the report.

The run must finish before the 31 December 23:55 stop. Never touch miniF2F Test.
