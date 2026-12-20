# E61 · New stochastic expert-iteration supply on training failures

E54 used older greedy checkpoints. Test the newer name-conditioned E46 L policy at both widths with one greedy proposal and seven temperature .8 samples per root, followed by the same automatic finisher. Keep training seeds 29 and 41 separate. Sample seed 29 first. Use both widths and seed 41 for replication and coverage, even if the first run is negative. No teacher sampling, fitting or development readout here. Limit all four generation tickets together to .5 medium GPU-hours, after E59b. No use of the experiments' outcomes to select the most promising policy. The policies already trained on these human prompts. The estimand is the quantity of verified alternative training supervision.

## Eligibility

Use the E15 training order starting **after** the 1,024 E54 roots. Revalidate E36, E42 and E45 provenance and marker, grammar, length, declaration, control and visible-prompt screens. Skip any retrieval winner. Require that the supplied human first move and the goal identifier heuristic are representable and both fail with a Lean error under the same postlude. Never use a timeout, an unsupported slot or missing feedback as a negative. Take the first 1,024 such roots in order or all eligible if fewer. Neither historical nor fresh neural outcomes enter selection. The original human move can still be a good open transition. Preserve that reference.

Certify each eligible candidate with two unmodified passes and a fresh declaration suffix. Share only exact script keys. Record distinct completions, prompts, actions, files, tactic families, greedy versus sampled increments, independent attempts, rejection reasons, empirical within-policy solve multiplicities, seven-of-eight roots, and generation and verification costs. Samples correlate, and the greedy draw is not an independent stochastic sample. Measure a separate eight-stochastic-attempt reliability estimate before any subsequent adaptive training. Avoid calling an incremental closure a new mathematical problem.

Consider a matched same-prompt imitation and expert iteration pilot only if a single policy yields at least 50 verified alternative prompts from at least 20 files with 20 distinct strings, no certificate disagreement and at least two action families. Treat this as an engineering floor for a small learning experiment. Require a separate analysis of fresh on-policy reward variance, sufficient independent trajectories and held-out improvements before any RLVR investment.

## Panel receipt

Reviewing batches of 256 resulted in 1,792 eligible candidate roots checked, 3,575 unique scripts, 2,836 Lean errors and 739 independently confirmed positives. No timeout or replay discrepancy. Retain the first 1,024 eligible dual failures across **569 training files**. Their zero-based E15 indices run from 1,031 through 5,864. The source and prompt checks and both control verdicts were reconstructed independently before any generation. The control screen used 13,562.46 CPU seconds over 393.08 elapsed. Each model receives exactly the E46 mixed context for its goal. The two widths share a random stream within each training seed and generate one greedy and seven sampled actions. Generation and new checks have separate receipts. A common script reuses its verified original and suffix receipts within E61. Ineligible slots do not become negatives.

Run CPU modules `track_d.fresh_panel` then `track_d.fresh_draw preflight` with one thread. Use `bash track_d/fresh_series.sh sample` and `bash track_d/fresh_series.sh verify` as separate processes. The first waits on the E59b final training receipt. Require 330 seconds of headroom and limit each generation loop internally to 270 seconds. Queue admission and in-process checks enforce the unchanged global cap and the additional half-hour sublimit. The combined report revalidates the sampled actions and every accepted script. All 129 CPU tests passed.

## Final E61 result · stop acquisition

[Aggregate evidence](../evidence/E61.json) preserves the frequency and unique-action histograms, tactic families, paired overlap, rejections and input digests. Each row used the same 1,024 hard training roots across 569 files.

| Policy | Greedy sites | Additional sampled sites | All sites / files | Distinct strings | Families | Verified slots | Lean errors | Excluded | Timeout |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11M 29 | 1 | 2 | 3 / 3 | 4 | 3 | 6 | 5,376 | 2,808 | 2 |
| 11M 41 | 1 | 1 | 2 / 2 | 5 | 2 | 7 | 5,424 | 2,761 | 0 |
| 38M 29 | 1 | 3 | 4 / 4 | 5 | 1 | 10 | 5,445 | 2,737 | 0 |
| 38M 41 | 2 | 2 | 4 / 4 | 8 | 2 | 13 | 5,439 | 2,740 | 0 |

Across 32,768 slots, 36 verified attempts collapsed to **14 distinct site–action pairs, 14 strings and six sites**. The larger models shared three successes and the smaller models shared two. No policy reached seven successes out of eight proposals on any one root. Every credited action survived the two original checks and the fresh suffix check. The two timeout slots do not count as negatives for preference learning.

Sampling recovered sites missed by greedy decoding in all four cases. No individual policy reached even five sites against the 50-site floor, or 20 files or 20 distinct strings. No matched EI continuation or RLVR experiment is justified here. Aggregate generation cost was .1194 exclusive hours (429.84 seconds by rounded tickets), about 71.64 GPU seconds per union site. The complete E61 ledger including eligibility checks records 15.30 CPU hours, about 2.55 CPU hours per union site. These ratios describe this pipeline with cache reuse. Do not extrapolate to a fresh distribution.

This sample deliberately removes easy training successes, measures one action plus an automatic postlude, and reuses known human training prompts. It cannot rule out richer multistep demonstrations, different challenge strata, less restrictive action languages or a different-capacity policy. The mixed greedy and stochastic slate cannot estimate an independent eight-draw mastery probability. No new training data was consumed by a student.
