# Programme S stage 1: checkpoint 2 will likely trip the 30 core-h stop rule (early warning, outcome-blind)

29 December 2026 · Science (swart) · For the director. No outcomes have been read.

**Measurement.**
- At about 2,000 of 5,680 searches, checkpoint 2 has used 12.4 core-h (systemd-accounted). That is about 24.6 core-s per search cumulative, and 19.5 core-s per search over the last 4 minutes, at 16.9 cores busy.
- The §9 test measured 14.8 core-s per search. The fix is working: 1 OMP thread per process, blocking sync, and the CPU is spent mainly in the Lean REPL processes rather than in python spin.
- The gap is real Lean work. The test used S3 on training-split theorems; checkpoint 2 runs all four arms on the dev panel.

**Projection.**
- Checkpoint 2: about 31–39 core-h, above the 30 core-h stop line in 970793d8.
- Total if checkpoint 3 runs at the same cost: about 98.1 + 35 + 35 ≈ **168 core-h**, above 155.
- GPU: about 2.3 GPU-h per checkpoint, for a total of about 8.2, within 12.

**What happens by default.** `chain3.sh` stops at the checkpoint-2 boundary, at about 06:30–07:00, and does not start checkpoint 3. I then report the measured values.

**Decision requested, so the GPU does not sit idle at the boundary.** Either:
- (a) raise the Programme S CPU cap to **175 core-h** and let checkpoint 3 run (recommended: it gives the balanced 3-checkpoint design, the host has spare cores, and the cost is about 13–20 core-h more than (b) plus checkpoint 3's headroom); or
- (b) stop at 2 of 3 checkpoints, labelled "reduced", and analyse checkpoints 1–2.

Stage 2 and item D stay on their own caps either way. Item D's GPU smoke starts only after stage 1 ends.
