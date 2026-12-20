# E54 · Training-only yield after a common automatic finisher

E15 saw little novel supply beyond direct human closures. Compare the same cached BFS teacher, S17, S29, human first action H and goal-identifier heuristic F when given the E36 automatic finisher. No new sampling. No model fitting. Use E15 order and pinned source and rollout keys. Intersect with E45 human eligibility and E42 control-failure training sites. These sites already failed plain simp and the standalone automatic finisher. Screen for training and overlap criteria, same-declaration mentions, disallowed syntax and overlength proposals. Count E36, E42, H and F successes as the simpler controls. Restrict the primary supply measure to sites where both H and F finish with a Lean error, E36 and E42 have no success, and the tested model supplies a new verified action. Do not treat unsupported, timed-out, empty or failed replays as negative training labels.

Probe the first 1,024 E15 roots and check every eligible script with E24 cold replay and fresh suffix acceptance. Share only exact script receipts across arms. Require at least five additional roots for the union of generators, at least three distinct new action strings, no replay discrepancies, and a projection below 50 incremental CPU hours for the remainder before expanding to 8,192. The pilot gives a supply estimate. One hundred new prompts with a viable alternative and multiple files would justify considering a downstream same-root test. Avoid an RLVR run unless fresh-policy reward and trajectory diversity measurements separately justify it. The student samples here are historical and each site has only one draw per model.

## Result · stop at the pilot

812 of the 1,024 roots survived the source and prompt screens. Retrieval succeeded on 87, the human first action on 207 and the identifier heuristic on 34. Their union reached 235. Only 208 roots gave explicit Lean failures for both H and F with no retrieval success. The largest loss of contrast was H eligibility, with 385 unsupported or excluded actions. Of 2,724 unique scripts 260 passed all three checks, and 2,464 had Lean errors. No replay discrepancies or timeouts occurred.

| Arm | Eligible actions | Verified | Additional on the 208 |
|---|---:|---:|---:|
| BFS teacher | 511 | 70 | 1 |
| Student 17 | 598 | 4 | 0 |
| Student 29 | 615 | 4 | 1 |

The union added **two sites with two different actions**, missing both prespecified minima. Even allowing unknown H and F status would yield at most three extra teacher wins and one student win. This last figure is an exploratory upper bound on this sample. It does not turn unsupported human moves into failures. The samples are old and greedy, so this result leaves open the value of sampling newer policies on selected failures.

Private command `THREADS=1 CORES=10-11 /usr/bin/time -v bash track_d/cpu.sh track_d.postlude_supply 1024` consumed 9,290.62 CPU seconds and 324.36 elapsed seconds. No GPU or new training. A linear projection of 18 additional CPU hours is within the cost gate but not justified by the measured supply. Preserve the results and stop this collection. Do not start on-policy RL on this evidence.
