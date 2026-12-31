# E57 · Does the longer curriculum change proof yield under feedback?

## Frozen before reading E53 proof results

Apply the E53 models directly, without another adaptation or development-set selection. Compare broad versus compact at each width, and 38M versus 11M in each pool. Use both independent seed restarts and the same two 512-site panels as E47. The absence of the E46 local-name adaptation changes the policy family. Compare E47 hybrids only descriptively. The symbolic control is the exact E47 symbolic search, whose first four actions already found 194 and 92 opening solutions independently. All results are development measurements.

Dispatch four symbolic proposals before requesting the neural policy at the root. Use the same E47 ordering, prefixes, retrieval models, state deduplication, action grammar, automatic postlude, priority and admissibility rules. If all four fail, let the policy supply both remaining root proposals with retrieval backfill. At the second and third nodes, take the first symbolic proposal, then alternate neural and symbolic until four. Each expansion gets a fresh eight-way slate from the state alone. Training seed, sampling stream, search order and root batching are paired across widths and pools. Child sampling can diverge once frontiers differ.

Run each restart independently and report both as well as sequential first success. Limit each to 6 + 4 + 4 probes and two additional clean checks per acceptance. Use clean individual prefix calls throughout, with identical cached scripts charged back in full. Count no proof from the experimental E55 instrumentation. Verify final proofs with both original and fresh names. Include all sites, also unusable headers, failures and exhausted frontiers. Attribute incremental feedback to cases where neither opening succeeds. Count additional solutions beyond the broader automation portfolio separately. An extra solution may displace an earlier win.

Report E47 caps on calls, elapsed time, generated tokens and parameter-positions, plus 100 hash-order aggregate budget replays. Include amortized generation time at a node only after dispatch. Charge all opening Lean calls and all retrieval. Include training, inference tickets and CPU costs separately in the ledger. Record independent paired 95% file bootstrap intervals, losses as well as gains, on the same sites. Estimates across seeds share the same tasks. The E53 width comparison is matched exposure, with different training compute. Preserve negative results.

Authorize internally at most 1.5 medium GPU-hours of additional inference, within existing global controls. Check each receipt and checkpoint. Start after E53 and E49 generation, one ticket at a time, with CPU replay pipelined across cases when possible. On failure or an unconfirmed handoff, stop the queue and resume from valid receipts.

## Reproduction

Run `THREADS=1 CORES=15 bash track_d/cpu.sh track_d.deferred_tree prepare` on CPU. This reconstructs all E47 opening scripts from the identical source prefixes, checks their costs and unmodified acceptance and prepares the same eligible residual prompts for all four width-by-data conditions. The counts were 823 / 925 prompts out of 1,024, with seven unusable headers and 194 / 92 earlier successes. Run `bash track_d/deferred_series.sh sample` and `bash track_d/deferred_series.sh check` as separate processes. Only the former queues GPU work. Its final prerequisites are the last E53 fit receipt and the last E49 sample receipt. Per sampling ticket require 550 seconds of guard and limit the generation loop to 480 seconds. Support hashes include exact batch membership, checkpoint bytes, prompts and seeds. Alternate width order. Reuse the original symbolic cache read-only. Use the private deferred cache for new keys.

## Final E57 results

[Full aggregate curves, independent runs, paired comparisons and costs](../evidence/E57.json) contain no model inputs. Both panels and all failures remain in the 1,024 denominator. The symbolic comparator uses E47's two orders. The second order has a much weaker opening, so it is important to show both. Orders change with the seed, precluding attribution of between-restart differences solely to training randomness.

| Policy | Separate runs 29 / 41 | Opening union | Verified union | Outside 242-site portfolio | Any open step | Confirmed total calls | Tokens | Replay seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Symbolic | 214 / 122 | 210 | 227 | 15 | 632 | 16,344 | 0 | 51,156 |
| 11M compact | 218 / 149 | 217 | 238 | 27 | 626 | 16,494 | 1,065,142 | 52,063 |
| 38M compact | 220 / 156 | 217 | 247 | 34 | 643 | 16,649 | 1,095,884 | 53,711 |
| 11M broad | 221 / 156 | 218 | 245 | 32 | 640 | 16,578 | 1,080,751 | 53,731 |
| 38M broad | 221 / 165 | 220 | 245 | 33 | 638 | 16,469 | 1,080,475 | 54,215 |

Open steps are intermediate probe observations. Count only accepted completions as proofs. The four hybrids added 21, 30, 27 and 25 solutions beyond their respective opening unions versus 17 for the symbolic search. Relative to the symbolic union the paired gains / losses were 16 / 5, 26 / 6, 23 / 5 and 23 / 5. File bootstrap 95% intervals for net differences were [0.00, 2.37], [0.84, 3.21], [0.59, 2.94] and [0.68, 2.92] percentage points. The hybrids share symbolic actions, retrieval and a finisher. Neural actions appeared in only 19, 28, 27 and 29 accepted paths. Changes in ordering can also change coverage.

The 38M minus 11M contrast on compact data was +9 (20 wins, 11 losses, −0.30 to +2.04 points), on broad data zero (16 wins, 16 losses, −1.08 to +1.15). The broad minus compact contrast was +7 at 11M (−0.63 to +1.92) and −2 at 38M (−1.05 to +0.71). Results support complementarity with the fixed symbolic search on these development sites. They leave the width effect uncertain. Neither this study nor E47 isolates an independent causal effect of feedback against a matched number of fresh root-only samples.

| Global cap, mean across 100 orderings | Symbolic | 11M compact | 38M compact | 11M broad | 38M broad |
|---|---:|---:|---:|---:|---:|
| 15,890 probes | 227 | 236.16 | 243.20 | 242.21 | 243.58 |
| 16,344 calls including acceptance | 227 | 235.90 | 242.72 | 241.81 | 243.14 |
| 50,000 sequential replay seconds | 222.08 | 228.84 | 230.30 | 228.17 | 226.30 |
| 1,083,858 generated tokens | — | 238 | 244.51 | 245 | 245 |
| 150 trillion parameter-positions | — | 238 | 79.60 | 245 | 80.07 |

Each cap is applied separately. Reordering the same sites measures budget sensitivity. These 100 replays are not independent replications. The broader-policy ordering reverses with elapsed time versus calls. The work proxy charges repeated padded prompt processing, so expensive policies exhaust the cap before visiting many sites. It measures neither FLOPs exactly nor mathematical skill conditional on a visited problem. The 242-site historical union also uses a different budget. Actual incremental E57 charges were .4044 GPU hours and 18.35 measured CPU hours including preparation, checks, reporting and reuse of exact script verdicts. Earlier symbolic and training costs remain in E47 and E53. Sequential replay times recharge shared calls in full.
