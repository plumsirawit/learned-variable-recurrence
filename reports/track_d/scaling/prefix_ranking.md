# E34 · Ranking recent local names by conditional action likelihood

The E33 local recency control was at least as useful as weighting the same source by token similarity on overall proof counts. Can a from-scratch student allocate a smaller number of Lean calls better? Freeze the E33 eight most recent proposals exactly and score only, with no new Lean calls or policy tuning. Compare at one, two and four original slots, with a saturation check at eight. Replay cached E33 judgments. Report extra successes over the frozen 74 / 75 controls at every depth. Treat the main and additional development panels separately. The second panel influenced this question through E33, so this is an exploratory analysis.

Score all nonempty proposals up to 127 action tokens with the original 384-token goal suffix. Use FP32 CPU teacher forcing and rank primarily by mean action NLL including EOS. Compare total NLL as a length sensitivity and shortest encoded action as a control. Preserve source recency for ties. Put any overlength entries last. Keep empty slots at the end. A proposal rejected by Lean or the grammar still uses a slot. Show the exact expectation for a random permutation of nonempty entries. The ranker sees no verification result. Compare both seeds and both widths of E20 T, E20 C and E23 repeated C at the selected rates. No checkpoint selection using these panels. Report CPU scoring time separately from standalone Lean calls simulated. The full eight-slot bound is fixed by the retrieval candidate set.

## E34b · Goal dependence

After the initial main panel, before looking at the additional panel, add two negative controls. For each unchanged recent-name slate, score with an empty goal and with the goal at index (i + 257) mod 512 in the same panel. The latter is a single fixed permutation with no fixed points. Compare each of the 12 policies with its own original order, keeping mean NLL as primary. Randomly unrelated goals introduce distribution shift and can share a file or symbols. The empty prompt is out of distribution. These are sensitivity checks, not trained unconditional baselines. Keep all student, training and sampling decisions unchanged.

## First readout · 08:54 UTC

The [full curves](prefix_initial.tsv) include overall and marginal verified proof counts, early stopping, simulated standalone Lean timing and separate measured CPU scoring. Each slate used the same eight slots per site. The main / additional slates had 3,730 / 3,676 nonempty candidates. All fit the action token cap. Each student scored every nonempty entry, then the evaluation applied the frozen grammar and prior script checks. Do not sum the repeated costs across depth or comparison rows.

| Ranking | First overall, main | First extra | First overall, additional | First extra |
|---|---:|---:|---:|---:|
| Uniform in expectation | 30.7 | 5.0 | 28.4 | 4.9 |
| Most recent | 41 | 15 | 32 | 10 |
| Shortest | 38 | 12 | 39 | 9 |
| 11M T | 58 / 59 | 20 / 21 | 47 / 49 | 11 / 12 |
| 11M C | 61 / 60 | 21 / 22 | 53 / 49 | 14 / 13 |
| 11M repeated C | 61 / 56 | 22 / 18 | 48 / 47 | 10 / 11 |
| 38M T | 57 / 62 | 19 / 22 | 48 / 50 | 11 / 12 |
| 38M C | 61 / 60 | 21 / 22 | 52 / 49 | 12 / 12 |
| 38M repeated C | 55 / 57 | 17 / 17 | 48 / 48 | 11 / 12 |

**A useful low-depth result.** With mean NLL, all twelve students beat recency on the first slot on each panel. Within-policy file intervals excluded zero in 24 of 24 comparisons against recency and 23 of 24 against shortest. Multiple correlated comparisons on development data limit the inference. Width was less important than whether the ranking was neural. At depth four the goal is closer to saturation. All policies must reach exactly 75 / 59 sites by depth eight.

11M short C ranked all slates for 354–361 CPU seconds on main and 370–552 CPU seconds on additional. At depth one it used 496 versus 495 calls on main and 504–505 versus 501 on additional. Summed first and replay durations to early exit were 1,499–1,507 versus 1,433 seconds on main and 1,545–1,557 versus 1,501 on additional. Earlier verification cached exact scripts, and the durations represent standalone process wall seconds. Ranking adds overhead. Its benefit is finding more proofs at a small call budget. Once a full eight attempts are affordable, ordering changes latency but cannot add coverage. Other symbolic and retrieval controls remain possible.

## Negative controls · 09:53 UTC

[Complete first-slot differences and curves](prefix_controls.tsv). The comparison rows with empty or shifted goals have control minus original sign. Given an empty goal, first-slot successes across the twelve students fell to 26–32 on main and 24–28 on additional. Permuting goals across sites gave 28–36 and 26–29. Paired losses from permutation were 20–32 and 19–26 proofs. Each file interval for a control change excluded zero. Beyond the symbolic unions, permutation left only 2–7 and 3–5 successes. This confirms the rankings depend on the supplied goal. [E35](lexical_ranking.md) shows why dependence alone is insufficient to infer a learned advantage over inexpensive spelling matches.

Reproduce with `bash track_d/prefix_rank.sh`, `bash track_d/rank_controls.sh` and `bash track_d/prefix_readout.sh`. Use four CPU processes of three threads each. The latter two wait for earlier scores. Over both panels and both control contexts, the four scoring jobs used 24,521.09 CPU seconds including startup and preparation. Wall times differed with concurrent CPU work. No GPU expenditure for E34.
