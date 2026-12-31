# D1-E12 · Paired replication against the name control

Frozen before any new compiler checks or decoding. Use all 194 direct roots in 66 development files absent from the first 1,312 Track D sites, plus the next 318 distinct eligible roots from the previously seen files in E5 order. Keep these strata separate alongside the 512-root total. Human labels are unavailable to the proposer. Other project diagnostics may have touched these development files. These are new to this Track D protocol. Do not claim independent test accuracy.

1. Replay aesop and grind on all 512. Treat their union as the common base. Preserve all failures and recheck every positive.
2. For each miss, check the first four E10 names (including plain simp), no postlude, no replenishment. Separately check the E7 T and J greedy actions (one slot each) for seed 17 and repeat training at paired seed 29. Use the selected peak 0.001 for each, unchanged 12k × 32 E7 settings, new coupled draws for the second seed. No early stopping. Use the original E7 grammar and 24 GiB per worker throughout. Report exact matched one-slot comparison, name coverage at four and each model's gain beyond the four. Invalid or uncheckable outputs count as misses.
3. Report the primary per-seed paired differences and within-seed T/J overlaps, retaining raw counts by stratum and clustering uncertainty by source file. Compare the marginal value of the neural arm beyond the cheap prefix against repetition across training seeds. No credit beyond a seed's own slots. A union of two seeds is a separately priced diagnostic. Evaluate v2 separately after its calibration if useful.

Reuse verified supported slots to study cost and candidate ordering. No RL or architectural claim. Require cold verification on all positives. Use the scratch checkpoint as input only to its own inference arm.

Second seed uses 29 for model initialization and 20261223 for the coupled example stream, compared with 17 and 20261211. Reuse losses and schedules from E7. Both student decoders run in cached FP32 on CPU. Resample files with replacement 3,000 times (seed 20261219) within each reported panel and compute percentile intervals on percentage point differences relative to the first name call. Include the common base in the denominator. These exploratory intervals quantify file variation only.

## First seed

| Stratum | Roots | Base | Additional names 1 / 2 / 4 | T | J |
|---|---:|---:|---|---:|---:|
| Previously unused files | 194 | 12 | 4 / 4 / 4 | 1 | 0 |
| New sites in seen files | 318 | 32 | 4 / 6 / 8 | 1 | 0 |
| All | 512 | 44 | 8 / 10 / 12 | 2 | 0 |

T solved no roots beyond the first name-only call. The file bootstrap interval for T minus the first name slot is −2.38 to −0.22 percentage points overall, with each stratum separately reaching zero. Six paired disagreements all favor the simple heuristic. These observations come from one optimization seed and require the second run. Greedy cached CPU decoding took 55 and 55 seconds for the 468 residual roots (268 and 265 CPU seconds). All credited proofs rechecked.

### Second seed

Seed 29 produced 4 T wins (3 fresh-file and 1 seen-file) and 1 J win (seen-file). Both added one root beyond the four heuristic slots. T shared three of its four wins with the first name slot. The file interval on T versus the first name was [−1.77, 0.00] pp, and J versus first name was [−3.01, −0.19] pp. Again the control is a stronger first call. No claim of zero neural complementarity. Both fits together used 0.1899 exclusive GPU hours, charged to E14b too. Verification and CPU generation took 1,909 CPU seconds and 364 wall seconds.
