# E47 · Integrated search on the original two development panels

## Protocol frozen before search

Use both existing E46 panels, each 512 roots, regardless of prior outcomes. No new development selection. Compare 11.33M and 38.24M E46 L policies to a retrieval and automation search. Run two independent searches in order, seed 29 then 41, using fresh stochastic streams and a distinct symbolic order in the second. Use the second only after first failure for combined costs. Measure independent outcomes as well. Use no answers from neighboring proofs beyond earlier source declarations. Track how many of the successes the existing larger symbolic portfolio already covers.

Adopt [Science's restart recommendation](https://github.com/plumsirawit/learned-variable-recurrence/blob/095db41/reports/handoff/science_to_engineering/2026-12-19_search_budget.md) on main at 095db41. Its m4_search.py uses in-process state handles, cumulative log probability, deduplication and a cold final file check. Retain prefix states, deduplication, a priority queue and cold verification. The engineering decoder returns sampled actions without scores. Use rank with a depth preference across the two further expansions. Replaying paths from scratch costs more but avoids stale handle recovery and uses the same trusted source prefix as E46. Do not compare calls or absolute latency with the science REPL.

Each search gets up to six distinct eligible calls at the root and four per further expansion. Interleave two symbolic actions, then policy and symbolic proposals alternately. Backfill empty slots with symbolic actions. The control uses only that symbolic queue. Mix E39 grouped simp, E43 apply and simp, E33 goal identifiers, and standard tactics. Try the same automatic finisher at every step on each remaining goal, falling back to skip if no closer works. Keep these calls in the script, including partial subgoal progress. Recompute context from Lean output for every expansion. Exclude unchanged or repeated states from the frontier. Deduplicate within each independent search. No action outside E24's reviewed grammar or direct name references to the target. Fail closed on malformed or warning-bearing evidence of admissions. Require two fresh cold axiom checks on every success, including a fresh declaration suffix, with E24's axiom restrictions. The probe alone earns zero.

Measure per-root success at 4, 8, 14, 28 search calls, after one search and both. Count two additional acceptance calls separately and report caps including these. Show paired differences and file resampling intervals, novel wins beyond E33+39+43, progress, goal duplication and cost. Include matched cumulative sampled tokens, batches of eight candidates per node, parameter-position work and elapsed seconds. Time is the sequential replay cost of each attempted Lean action through the first success plus acceptance, retrieval and amortized measured GPU batch generation, excluding queueing and model startup. Report actual pipeline GPU charges, CPU consumption and wall duration separately. Persist results by full script digest and share work across policies. Charge the same measured calls and times for reuse. This is an offline budget curve. It cannot measure interactive serving latency.

The 48-site plumbing check ran 192 paths including invalid actions and repeated sites. Eight scripts passed both independent replays, 49 returned goal text, six had admission warnings and 129 other errors. All 37 open skip probes preserved their goal exactly. At 513 aggregate probe seconds this gives a loose ceiling near 86,016 unique calls × 2.7 seconds or 65 CPU-hours before cold checks for 1024 × 3 × 2 × 14, less with sharing and early termination. Re-estimate with measured counts. Allow at most two additional medium GPU-hours for downstream generation before reassessment. Reuse E46 root slates without recharging the GPU ledger.

## Reproduction

Use the isolated repo on Ribeiro with the E46 generation receipts. Run `bash track_d/search_series.sh symbol` then use separate `policy` and `sample` modes. Only one CPU search writer runs at once. The symbol job is allowed to overlap E41 and E46 via the global worker slots. The sample mode queues one child generation ticket at a time after the E46 chain. Use seed-29 and seed-41 E46 stream zero at the root and wave-specific child draws. The independent decodes within a width differ by both training and sampling. Across widths seeds are paired but changed frontier membership can alter the batching of the second and third expansions.

Calls are ranked by their zero-based index minus parent depth, with generation order breaking ties. Every action is followed by the same automatic postlude plus a final skip fallback. Any remaining goal is retained. Count only distinct goal texts per restart. The 7 unbalanced headers remain failures in all denominators. Do not combine outcomes across arms for the paired comparison.

### Matched budgets

Compute results with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.search_report`. The report independently traverses every visited path and checks its cache key, reachability from the actual goal, status, timing and replay count. Use aggregate sampled token caps 256 / 512 / 1024 / 2048 and 1 / 2 / 3 / 6 scheduled nodes. Each neural expansion decodes an eight-way slate. The padded inference proxy counts parameters times actual batched positions, including eight prompt copies and excluding the last sampled token which never enters a forward pass. Use 100 / 200 / 400 / 800 billion parameter-positions. The proxy omits attention and hardware efficiency. Use measured elapsed caps 15 / 30 / 60 / 120 seconds as a separate view. Combined caps include two fresh acceptance compiles. Equal caps need not yield equal use when a frontier empties or a proof succeeds.

## Symbolic reference

The first search verified 196 / 209 / 214 of 1,024 after the successive expansions. There were 556, 384 and 264 unresolved roots with a nonempty frontier. The second order yielded 121 / 122 / 122, with 405 / 167 / 125 remaining active. This second order puts off standalone automation. It added 13 to the stronger order, reaching **227** (120 main, 107 additional). Treat the second order as one component of a portfolio. It would be a weak standalone reference. Compare against the stronger first search as well as the combined result.

## Results · 17:49 UTC

At identical caps the 38M hybrid verified three more theorems than 11M, gaining nine and losing six (paired exact p=.607, file interval −0.47 to +1.03 percentage points). Gains over the symbolic search were +8 for 38M (12 gains, four losses, p=.077, interval 0.00 to 1.57) and +5 for 11M (11 gains, six losses, p=.332, interval −0.29 to 1.29). **We did not find an amplified width effect from feedback.** Both neural searches gained 20 distinct cases over their respective opening unions.

| 1,024 paired sites | Symbolic | 11M | 38M |
|---|---:|---:|---:|
| Opening union | 210 | 212 | 215 |
| First search | 214 | 214 | 216 |
| Second search independently | 122 | 165 | 168 |
| Combined verified | 227 | 232 | 235 |
| Main / additional | 120 / 107 | 120 / 112 | 121 / 114 |
| Beyond original 149 controls | 90 | 94 | 96 |
| Beyond 242-case broader symbolic portfolio | 15 | 16 | 18 |
| Sites with an observed new open state | 632 | 632 | 639 |
| Novel / duplicate states | 2,109 / 2,883 | 1,995 / 2,276 | 2,081 / 2,323 |
| Search calls / cold calls | 15,890 / 454 | 16,035 / 464 | 16,155 / 470 |
| Sequential replay seconds | 51,156 | 51,843 | 52,039 |
| Replay seconds per proof | 225.36 | 223.46 | 221.44 |
| Sampled tokens / padded positions | 0 | 1,099,794 / 13,416,168 | 1,083,858 / 13,502,808 |
| Amortized GPU generation seconds | 0 | 283.93 | 384.51 |

In first-success execution order, 18 / 21 / 21 proofs use feedback. Each arm has one such case independently solvable in the other opening. Fifteen small and 19 large successful paths include a neural proposal. Ten of the 11 small gains and all 12 large gains against this search control include a neural proposal. The remaining small gain comes from the changed symbolic order. A proposal marked neural can also occur in the symbolic queue. This is path attribution. Only the paired outcomes measure the net benefit of the search policy. The pre-existing broad portfolio itself verifies 242, more than any individual search here, with many more attempted scripts. A union of 260 with 38M is an additional-cost result.

| Fixed per-root caps, increasing left to right | Symbolic | 11M | 38M |
|---|---|---|---|
| 4 / 8 / 14 / 28 probes | 194 / 205 / 219 / 227 | 194 / 207 / 222 / 232 | 196 / 209 / 224 / 235 |
| 15 / 30 / 60 / 120 replay seconds | 174 / 202 / 216 / 223 | 176 / 208 / 220 / 227 | 174 / 209 / 220 / 231 |
| 256 / 512 / 1,024 / 2,048 sampled tokens | All 227 | 107 / 200 / 222 / 232 | 108 / 203 / 226 / 235 |
| 100 / 200 / 400 / 800 billion parameter-positions | All 227 | 214 / 229 / 232 / 232 | 0 / 199 / 219 / 235 |

The work proxy charges a complete eight-way slate before using its results. Even the first 38M batch exceeds the lowest work cap. A production solver could reduce the number of simultaneous samples, defer generation until after symbolic failures or select a smaller policy. Neural inference work is 3.40 times higher at 38M. Measured generation is 1.35 times slower and CPU verification dominates integrated cost. The wall curves use measured action times shared across repeated calls and can be sensitive to other CPU users. Fit costs, model load, process startup and scheduler delays are separate.

### Additional aggregate cost sensitivity

Run `THREADS=1 CORES=12 bash track_d/cpu.sh track_d.search_costs`. This post hoc replay follows 100 fixed hash permutations of all sites, executes through first proof or exhaustion, and stops the entire sequence when the next complete site would exceed a global cap. No partial credit, skipping or outcome-based reordering. Means quantify sensitivity to scheduling, without providing new observations.

| Global budget | Symbolic | 11M | 38M |
|---|---:|---:|---:|
| 15,890 probes | 227.00 | 229.90 | 231.29 |
| 16,344 calls including cold acceptance | 227.00 | 229.85 | 231.15 |
| 50,000 replay seconds | 222.08 | 223.95 | 226.13 |
| 1,083,858 generated tokens | — | 228.82 | 235.00 |
| 150 trillion parameter-positions | — | 229.05 | 67.53 |

At the smallest actual aggregate call budget the 38M advantage drops to 1.39 proofs over 11M. There are diminishing returns to running a complete neural slate at every node. Prioritize early symbolic exits and targeted new candidates. E47 used **.1021 additional exclusive GPU hours** over existing E46 root slates and about **26.0 core-hours** including search, plumbing, replay and tests. The CPU wave jobs took 3,603 wall seconds summed, plus waits and analysis. Their order and cache reuse make their individual wall times unsuitable as a model speed comparison.
