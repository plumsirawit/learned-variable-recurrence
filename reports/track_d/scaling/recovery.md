# E28 · Real checkpoint rehearsal

Verify resume across separate processes at 38,236,160 parameters. The existing unit tests exercise small configurations on CPU. Here use seed 29, standard AdamW, BF16 and the selected .0003 peak, shortening the two phases to 96 dense and 144 action updates. Retain batch 32, context 512 and exact source indices from the first steps of each original phase. The CPU preflight found 1,572,864 dense and 176,835 action targets. Timing and weights have no scientific proof credit.

Run continuously, then independently from scratch through step 49. Trigger the ordinary guard checkpoint on that step. Exit the entire interpreter and release the GPU. Start again under a separate lock, confirm checkpoint digest, resume through the optimizer reset at 96 and interrupt at 157. In a third fresh process, finish from the second digest. Honor real interruptions first. Keep a receipt for each process. On CPU compare the stage model, final model, optimizer state, CPU and GPU RNGs, calibration, step and exposure totals. Report bitwise differences even if losses agree. Reserve at most three .05-hour turns under the existing cumulative cap. This is a controlled checkpoint stop. A killed kernel, filesystem fault and corrupted hardware are outside this test.

## Default GPU path · 03:30 UTC

The three turns completed and charged .0189 exclusive GPU hours. Recovery preserved the exposure counts and CPU and CUDA RNG states exactly. All 74 model tensors differed at both comparisons. Maximum absolute differences were .00805 at step 96 and .02092 at step 240. Of 222 optimizer tensors, 148 differed. Final calibration losses were 1.79736 continuous versus 1.79353 interrupted.

The initial training and calibration panels were identical. At step one the gradient norms already differed (30.2823067 continuous versus 30.282526 interrupted). The divergence predates the first planned stop. This comparison establishes functional recovery under the default path. It cannot isolate numerical drift caused by recovery.

## E28b · Deterministic repeat

Keep E28 immutable and repeat in three fresh processes with torch deterministic algorithms required and cuBLAS workspace :4096:8. No change to other tickets, model, data, learning rate, seeds, stops or optimizer. Inspect step one, the first stage and final states. If unsupported, report the limitation. Successful equality would apply to these pinned builds and settings alone. Charge at most three .05-hour turns within the cap.

## Deterministic result · 04:08 UTC

**Exact recovery succeeded.** The three E28b turns consumed .0190 exclusive hours. All 74 model tensors matched exactly at the phase boundary and again at completion. All 222 final optimizer tensors, both RNG states, exposure counters and step counts matched. Calibration losses were 2.87155008 at the boundary and 1.79983008 at completion on both paths. The continuous training loop took 17.78 CPU seconds versus 17.06 in E28. Process startup, data load and checkpoint writes are separate. This is too short for a throughput claim.

For a future pilot requiring bitwise reproducibility, configure the deterministic backend before CUDA initialization and test again at the intended shape. The default path suffices for operational continuation with numerical drift. Keep the already frozen comparisons on their original backend. The paired initializations and training data are controlled there but they cannot be treated as bit-identical reruns.
