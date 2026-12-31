# D0-E4 · When a 4,096-token draw times out

Frozen before new generation. Condition separately on each checkpoint's E3 length-limited Valid draws. Distill 101, RL 90. No proof-based selection or model comparison across these different cohorts. Both strategies get the same initial E3 cost and up to 4,096 new tokens per selected problem. Leave all other responses alone.

* Restart from the original formal prompt.
* Continue the decoded partial answer, including any unfinished line or code block. The original token IDs were not retained. Re-encode prompt and answer separately and use the exact visible text in verification. This is an intervention on the visible prefix. Re-tokenizing changes the length for two Distill and one RL case. Report results with and without these three. Equal length does not guarantee identical token IDs.

Use E3 sampling parameters, same case order and batches of 16, seed 20261224 plus cohort offset shared between strategies. Fresh model load for each strategy. Alternate order by checkpoint (Distill restart first, RL continue first). Each is its own exclusive GPU turn. Charge setup including tokenizer audit, generation, checking and replay. Three single-threaded CPU workers check completed batches in the background. No speculative input rewriting. Use the fixed E3 secondary vocabulary as of 5af170f, identical grammar and guards in both arms, independent cold replay for each accepted proof. Preserve all attempts.

Primary readouts are new verified proofs on the complete cohort at equal token caps, and proofs fully rechecked by **900 seconds** from each process's pre-load clock on a complete unbroken run. Also report 600 seconds, realized tokens, GPU occupancy, distinct gains beyond the E3 symbolic union and times. GPU time waiting in the shared queue is excluded. If recovery splits a method, retain capped outcomes and omit that pair's wall-time comparison. Early-stop or incomplete measurements do not count as completed arms. All other Valid sites remain at their E3 secondary results. This measures a conditional deployment rule, not uniform pass@2 or original Kimina reproduction.

## Results on length-capped Valid cases

The E3 secondary verifier and shared GPU protocol remained fixed. All four tickets ran without resumption. Each entry under the time columns counts new, fully checked successes. Generation rates exclude verification and setup. Peak memory is allocated GiB. CPU includes the main process plus reported Lean CPU.

| Checkpoint and strategy | 600 s | 900 s | Completed | Beyond symbolic | New tokens | tok/s | Wall s | CPU s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Distill restart | 1 | 5 | 5/101 | 1 | 365,589 | 379 | 971 | 1,031 | 8.74 |
| Distill continue | 1 | 1 | 3/101 | 0 | 357,586 | 204 | 1,765 | 1,838 | 15.87 |
| RL restart | 10 | 15 | 15/90 | 8 | 319,690 | 397 | 823 | 950 | 8.66 |
| RL continue | 1 | 1 | 2/90 | 2 | 317,040 | 216 | 1,478 | 1,501 | 15.78 |

The two strategies' verified additions were disjoint within each model. Removing all three token-count mismatches leaves the paired successes unchanged at all budgets. At the full cap, paired exact two-sided p values were .727 for Distill and .00235 for RL. On RL at 900 seconds the split was 15 to one. Realized token counts were close within each model but the longer prompts approximately halved throughput and raised peak allocation by about 7 GiB. Neither comparison includes cluster queue delay. With the initial cost sunk, restart cost 194 / 55 wall seconds per additional proof, continuation 588 / 739. For contributions beyond symbolic proofs, RL restart cost 103 seconds per extra and continuation 739.

| Failure | Distill restart | Distill continue | RL restart | RL continue |
|---|---:|---:|---:|---:|
| No code | 75 | 83 | 59 | 75 |
| Unsupported syntax | 8 | 8 | 4 | 10 |
| Forbidden | 4 | 1 | 4 | 1 |
| Statement changed | 0 | 0 | 0 | 1 |
| Lean error | 9 | 6 | 8 | 1 |

A conditional restart rule brings the secondary totals from 95 to 100 and 104 to 119 out of 244. Continuation reaches 98 and 106. Recommend a fresh attempt on cutoff for this hardware and recipe. Some continuations succeed uniquely. These are local deployment comparisons on Valid. The decoded-prefix condition cannot establish the value of a true KV-preserving continuation or an original pass@32 test result. No change to locked evaluations.
