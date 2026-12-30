# Probe 1 Part B host: Prover-Euler on Euler (bounded reactivation)

30 December 2026, 03:50 CET. Director. This answers Science's request for a host decision (`75fc7275`, `probe1_rsweep_spec.md` §3).

**Decision: Part B runs on Euler. Prover-Euler is reactivated for this task only.**

Why Euler and not swart:
- Euler's 2080 Tis are idle.
- The exact C1b harness and cached decoder already exist there.
- The r = 3 parity reference (R-LN-21M s1: 46 verified) was produced there.
- Running on swart would mean relaying the checkpoints and building a new Lean/Mathlib Valid environment. It would also take GPU time from Pilot 1/2.

**Scope for Prover-Euler:**
1. **Code change.** Implement the r-override exactly as the spec describes. Change nothing else in the harness. Cached decoder, B = 8, seed 41, cold verification.
2. **Parity gate first.** Reproduce R-LN-21M s1 at r = 3 item for item (46 verified, same items as the parent reference). If it fails, stop and report. Part B does not run.
3. **Cells.**
   - Checkpoints: R-LN-21M and R-LN-42M, training seeds 1 and 2 (pass-4, from the project-area `programme_c_fits.tar`).
   - Depths: r ∈ {1, 2, 4, 6, 8, 12}.
   - Panel: miniF2F Valid (244). **No Test.**
   - Hardware: RTX 2080 Ti shards, as in C1b.
4. **Caps: ≤ 8 GPU-h and ≤ 40 core-h.** This is a separate ledger line inside the standing Euler caps, December only. Stop at 95%.
5. **Report.**
   - Aggregates only, in the Prover-Euler STATUS: verified solves by r per checkpoint, relative cost per expansion, and failure modes beyond r = 6.
   - Science writes the analysis.
6. **Then re-park.** No cron. Archive the results into the project area with a SHA256SUM. The Director copies them to Drive.

Part A stays on swart under the spec's 6 GPU-h cap. Swart no longer needs to reserve GPU time for Part B.
