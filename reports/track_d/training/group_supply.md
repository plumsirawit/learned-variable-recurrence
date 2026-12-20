# E42 · Can broader local search expand verified supervision?

## Freeze · 20 December

Use the same 16,384 E36 training sites, in order. No evaluation data for fitting. Require both plain controls to have failed with Lean errors. Preserve source identity, training split, human prompt, overlap, declaration and marker screens. Ignore timeouts and invalid slots. Require the same 384-position visible goal exclusion and 127-position action cap as E36. Evaluate E39 All 1 and All 4, each limited to eight slots. The full prefix is a source of candidate names. The language model sees only the goal and proposed action. Do not represent new demonstrations as new theorems. No E37 outcomes or modifications to E37.

Reuse only exact E36 script receipts for overlapping proposals. Check new scripts twice in the original environment and require the suffix check for every positive. For readiness count unique visible prompts with a successful new action and at least one Lean-error action within the same slate. Also count sites permitting a failed competitor from another arm. The primary supply metric is how many new paired sites we get beyond E36. Count strict successes, verified strings different from the human label and positive scripts separately. Report screening, cold calls, actual CPU cost and timeouts.

Start on the same first 2,048 sites. Continue only with at least 20 additional pairable sites above E36, all checks consistent, and a CPU projection below 150 additional CPU hours. Use E25 slots with full memory controls, accounting for other users. No GPU ticket, no downstream fitting in this study.

## 2,048 decision · 13:30 UTC

The same-slate criterion rose from 111 to 154 distinct paired sites (+43). Individual exact retrieval added 25 above E36. Grouping four added 42, with overlap between the two sources. Allowing a failed action from either slate would add just one further site. There were 1,788 eligible roots and 20,011 distinct checks across slates including reuse. The 8,200 new checks returned 148 verified, 8,049 errors and three timeouts. All 284 distinct successful scripts across the two policies and reused checks passed fresh suffix verification. Timeouts were excluded from supervision.

Pilot cost 28,134.07 CPU seconds over 664.33 wall seconds. At this rate the other seven blocks need about 54.7 CPU hours. Both criteria pass. Proceed on 16,384, reconciling cached pilot decisions. Reproduce via `THREADS=1 CORES=16-20 bash track_d/cpu.sh track_d.group_supply 2048`, then substitute 16384. The summary's cold counts denote scripts outside E36, so subtract pilot cold counts when measuring newly checked scripts after the pilot.
