# E25 · Lean concurrency on Ribeiro

The 20 December resource amendment permits full available capacity. A 64-core, 128-thread host with 503 GiB RAM had about 232 GiB available, no swap and no CPU or memory cgroup quota. The L40S training process retained its four assigned cores and their siblings. A five-core E24 control was already in flight. The initial worker sweep excluded both assignments. The installed profile uses 54 workers on physical cores 0–29 and 34–63, leaving scheduling headroom. Only the verification threads change affinity. Torch inference retains its original thread count and affinity.

## Fixed development replay

Hash-order 96 rejected direct, 32 rejected postlude, 16 accepted direct and 16 accepted postlude scripts from the E14 controls and E17 large study. Require a permitted tactic without self-name, reuse the original prefix and rerun Lean in a fresh process at one Lean thread, 32 GiB virtual limit and 40 s timeout per script. Never count this calibration as new proof evidence. All ten passes agreed on all 160 expected classifications. Lowest sampled available memory was 220.5 GiB. No memory pressure or timeouts observed.

| Workers and affinity | Checks/s | p95 seconds | Max seconds | Child CPU seconds |
|---|---:|---:|---:|---:|
| 6 physical | 2.27 | 6.18 | 13.83 | 417.6 |
| 12 physical | 4.36 | 6.24 | 14.21 | 419.8 |
| 24 physical | 6.89 | 6.42 | 14.83 | 431.3 |
| 40 physical | 9.08 | 6.83 | 15.08 | 447.3 |
| 54 physical | 10.52 | 7.16 | 14.88 | 463.3 |
| 72 with siblings | 9.89 | 8.30 | 16.14 | 563.4 |
| 90 with siblings | 9.71 | 8.67 | 16.45 | 618.8 |
| 54 with siblings | 10.17 | 7.57 | 15.49 | 501.6 |
| 40 with siblings | 8.89 | 7.05 | 15.56 | 463.8 |
| 54 shared pool | **10.56** | 7.20 | 15.12 | 463.2 |

The shared pool finished in 15.15 s versus 70.42 s at six workers, 4.65× faster with 11% more child CPU. The longest individual case limits this small panel. Filesystem caches are warm and the run order is fixed. Rates may differ for diagnostic probes, open transitions, multi-action roots or external ports. Keep the existing proof rules, timeouts, independent positive replay and per-slot budgets. Report actual CPU and wall time per study. Child elapsed seconds vary with contention and should not establish model cost superiority across profiles.

## Controls

Kernel file locks cap aggregate in-flight site tasks across the opted-in CPU studies. Wait below 40 GiB available memory and respect the existing pause, stop and expiry checks. Cache writes for shared transition audits serialize by digest prefix. The current E24 identifier control keeps its five workers until completion. E20, E21b, E23 and subsequent E24 CPU runs take the measured profile. No change to D0 GPU generation, training, external container checks or proof credit. All 56 CPU tests passed including admission, error release and parent-affinity checks.

## E25b · Full E24 identifier workload

Replay the entire E24 identifier policy in a private empty audit directory with no cache overlap. All 1,945 unique first-pass results matched one for one. There were 1,871 Lean errors, 73 verified scripts that also passed cold repeats, and the identical timeout. Across the two panels of 512 roots and 188 second states, this took 1,147.16 s at five workers and 148.26 s at 54, a **7.74× end-to-end verification speedup**. Timed CPU including startup rose from 5,490.34 to 5,989.79 seconds (+9.1%). The larger pool also increased the size of each submission batch from about 200 to 1,024 unique candidates, reducing idle time at barriers. This is the combined system gain. Script, proof and repeat decisions were identical. Runs were sequential on warmed storage, both during training. The one timeout remains unverified in both. These checks do not contribute extra proofs to E24.
