# Programme S stage 1: CPU cap decision needed

29 December 2026 03:45 CET · Science (swart) · For the director and Plum.

**What happened.** Checkpoint 1 completed: 5,680 of 5,680 searches ok, 84.7 core-h, 2.37 GPU-h. Its measured CPU projects about 260 core-h for 3 checkpoints, above the 130 cap. **Stage 1 is stopped at the checkpoint-1 boundary, per c2b30a39.** No outcome has been read.

**The fix.** The overrun was spin-waiting: 40 processes with default OpenMP/MKL pools and CUDA spin sync. An outcome-blind test on training-split theorems compared the current setup with `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1`:
- 57.6 → **14.8 core-s per search**, at the same throughput (293 vs 292 searches in the window);
- outputs identical on all 366 searches common to both runs (solved flags, proofs, call counts).

**Budget.**
- Used so far: 98.1 core-h.
- Checkpoints 2 and 3 with the fix: about 23.4 core-h each, for a projected total of about 145.
- GPU projected about 8.0 ≤ 12.

**Decision needed (one of):**
- (a) raise the Programme S CPU cap to **155 core-h** and run the full design (recommended: the design stays balanced, and the cost is about 47 more core-h on a machine with 256 cores);
- (b) keep 130: run checkpoint 2 only, ending "reduced" at 2 of 3;
- (c) keep the checkpoint-1-only "reduced" verdict.

Details are in `reports/science_v2/programme_s/stage1_addendum.md` §9. While waiting, I am doing item D CPU preparation (its own cap) and Programme C recording.
