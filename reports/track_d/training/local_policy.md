# E37 · Can verified alternatives improve premise selection?

## Freeze · 20 December before new-site verification and before fitting

Use only same-cycle, from-scratch E20 C parents at both widths and both seeds, with identical starting tensors across follow-ups per parent. No teacher. Keep the E34 ranking score fixed (mean action NLL including EOS) with the same eight most recent candidate names and the E24 postlude. E35 identified exact spelling and split-name overlap as necessary controls. The aim is to improve first-slot strict coverage and cost, with depths two, four and eight as checks. No change in the search space. Do not generalize a ranking gain to free proof generation.

### Sites

Select the next 256 previously unused Track D development roots in the frozen E27 hash order, checking the existing E27 digest first. Use only development, leave at least 512 qualifying sites beyond this cohort untouched. This gives new theorem sites in previously used files. Goals contribute to overlap screens. Source prefixes and official human proofs stay private. The primary readout is on the new 256 sites. Keep the original 512 and additional 512 panels as secondary diagnostics. No new goal-dependent tuning and no test access.

Use the same fresh two-pass Lean verification and add the suffix audit before credit. Count all 256 including empty and rejected slots. Measure extra sites relative to plain simp, skip, aesop, grind and the four original goal-name proposals with the common postlude. These controls differ from the original 512 panels. Preserve that distinction. Include exact matching, split-name pieces, recency and shortest-first rankings with ties by recency. Preserve all outcomes until the data, rates, objective, schedule, checkpoints and scoring rules are frozen. Do not use the verification report to choose a policy.

### Continuations

Use E36 sites passing both original and suffix checks, outside both plain controls, with at least one accepted and one failed local action. Require a representable recorded human action of at most 127 tokens and exact membership in the original v2 training pairs. Exclude visible prompts matching any permitted development row and all E36 source flags. Shuffle the sites without replacement within passes and sample one eligible positive and one Lean-error alternative per draw. Use only training data to monitor pair losses. Limit the pilot to the existing small and medium widths.

Each run has 512 updates of 32 × 512 padded positions. Start fresh ordinary AdamW with E20 settings, 5% linear warmup, cosine decay to one tenth, peak one tenth of each selected parent rate (1e−4 and 3e−5 respectively), clipping at one. Match draws and budgets across the four children of each parent.

* **S** continues ordinary action imitation on 24 v2 draws. Eight alternative negatives are present in the forward pass with zero loss.
* **H** uses the first 16 common draws and eight recorded human actions on E36 goals, with the same eight ignored negatives. H versus S tests selecting the local goals.
* **V** substitutes verified local simp actions for those eight human actions, keeping the identical goals and ignoring the negative rows. V versus H tests action replacement.
* **P** uses exactly the same batch as V and adds a pairwise ranking loss on the eight positive and negative pairs. Add 0.1 times the mean softplus of five times (positive mean token NLL minus negative mean token NLL) to the token-weighted action loss. P versus V tests explicit contrast with failed attempts. This is pairwise supervised learning from symbolic search. There is no on-policy rollout or policy-gradient update.

Count 8.39M padded positions per child. Preserve gross training, labeled action and negative positions separately. There are 4,096 selected site draws per H/V/P fit. Paired seeds 29 and 41, identical schedules across widths. Use FP32 scoring and record any ranking drift relative to CPU E34 on the two previously used panels. Charge training and GPU inference to the cumulative medium cap. Estimate about 0.3–0.6 exclusive hours, subject to guard, with no obligation to use any surplus. Require at least 400 eligible goals from 50 training files, exact checkpoint parent identity and CPU tests before a fit. Stop if finite optimization, verification integrity or resource checks fail. Keep original development outcomes separate. Interpret the small new cohort as exploratory. Include discordances and file intervals.

Frozen 256 roots in 124 files with ordered digest `5f1ab41665e4221d2e2cf0d21d0c53cc6d93b8c3f28b8df378e68f5ea281d05f`. Leave 516 other qualifying sites out. Use `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.policy_panel freeze` and `bash track_d/policy_verify.sh` after scheduling E30. The scoring process will read only candidate names and goals. The report process will check the sealed outcome receipt after all follow-ups are frozen.

## Admission checks · 09:50 UTC

The E36 2,048-site pilot gave 108 eligible training pairs from 96 files after requiring compatible human examples, with 125 positive and 657 negative proposals. Thirty positives matched the human string. Three sites lacked a compatible target. All 223,421 ordinary examples survived the additional visible-prompt check. The pilot is for data validation only. Require the full E36 audit before training.

The new, main and additional panels have 1,901 / 3,730 / 3,676 scored proposals. The ordered JSON input SHA-256 is bound in the scorer. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.policy_score build` to reconstruct it. The CPU scorer matched the original NLL routine in a synthetic test. Interrupted CPU optimization reproduced model, optimizer and RNG exactly. Tests also check gradient direction, ignored negatives and common row schedules. Parent digests matched the previous artifact manifest. Require FP32 GPU parent scores to agree with prior CPU results to .05 absolute summed loss per candidate and at most one different top slot per old panel. Record every discrepancy. No output substitution.

Run `bash track_d/policy_series.sh`. Wait for full confirmation, then for D0 draw eight before taking another GPU ticket. Each 18-minute ticket covers one parent family or its score pass. The normal cumulative accounting applies. Checkpoint every 128 steps and on interruption, with input and policy identity checks. The complete S/H/V/P batch is fixed at 32 slots. Columns 1–24 bear imitation loss and columns 25–32 serve only the auxiliary comparison. The logged diagnostic pair accuracy has a meaningful same-goal interpretation for V and P. The ranking term affects optimization only in P. Full slates are rebuilt on interrupted scoring and completed policies are reused by identity.

Run `bash track_d/policy_readout.sh` for the final join. It waits for all four scoring receipts plus the new panel check. The readout verifies parent and child identities and rederives first, second, fourth and eighth slot coverage from the audited candidate outcomes. A CPU regression on main 11M C seed 29 recovered totals 61 / 68 / 72 / 75 and extras 21 / 26 / 30 / 32. The prescribed technique comparisons are S versus parent, H versus S, V versus H, P versus V, and V and P versus continued S. Compare widths at matched draws. Include exact and name-piece rankings separately. File intervals use the E24 paired resampling method. New checks are disallowed at reporting time.

## Fit and numerical reconciliation · 14:27 UTC

All 16 continuations ran for 512 steps, starting from the exact four approved E20 C parents. Four guarded fit tickets cost .1254 GPU hours, four scoring tickets .0430. The two 11M family loops took 67.54 / 67.48 seconds including checkpoints, 38M 149.58 / 149.41. CPU seconds for scoring cover per-panel scoring loops. Fit and rescore ledgers exclude general job bootstrap from CPU but include it in the exclusive charge. The early occupied-device abort and bounded availability request add .0068 hours separately. FP32 original parent CPU versus GPU scoring on the two earlier panels agreed on every ordering, with maximum absolute summed loss discrepancy below .000058 across all eight comparisons. The E37 label seal can now open.

## Results · 14:30 UTC

On the 256 newly opened sites, the 40-site automation union left **only eight** further sites that any of these proposals could solve. At full depth the 37-site recency slate and automation together reached 48. The first-slot counts below give verified / beyond automation. Each experiment uses the same proposal set. See [all depths, verification costs and secondary panels](local_policy.tsv).

| Selector | Unadapted | Ordinary S | Selected human H | Verified V | Pairwise P |
|---|---|---|---|---|---|
| 11M seed 29 | 31 / 5 | 31 / 5 | 32 / 6 | 33 / 7 | 33 / 7 |
| 11M seed 41 | 31 / 7 | 31 / 7 | 33 / 7 | 33 / 7 | 33 / 7 |
| 38M seed 29 | 32 / 5 | 31 / 4 | 33 / 6 | 33 / 6 | 33 / 6 |
| 38M seed 41 | 28 / 5 | 28 / 6 | 32 / 6 | 31 / 6 | 31 / 6 |

The lexical exact-match control gave 33 / 7, name pieces 29 / 5, recency 23 / 4 and shortest 24 / 3. At the first slot **no neural policy exceeded exact matching**. P tied exact on counts in three runs, each swapping three successes for three failures. The last P run gained one and lost three. The paired file intervals all included zero. Per-run P minus ordinary S was +2, +2, +2 and +3 in table order, while V minus selected human H was +1, 0, 0 and −1. P versus V gave identical totals. Most of the gain versus S is compatible with choosing the training goals. Neither the verified replacement nor pairwise loss provides a clear marginal benefit. At two slots exact matching reached 34, V and P each 35 and the strongest human H 36. At eight slots all policies necessarily tied.

**Optimization and cost.** P reached 97.9–99.1% on the last 128 training steps' pair comparisons versus 96.1–97.4% for V. These are sampled training pairs. The stronger training score did not translate into a primary coverage advantage. S had 457,692 / 462,006 action targets, H 450,610 / 456,736 and V and P 398,262 / 404,400 across the two seeds. The shared negative rows contained 110,606 / 110,258 tokens. Each fit used 8,388,608 padded positions. Peak allocated memory was about 3.1 / 6.0 GB at 11M / 38M. Scoring the new panel's 1,901 representable proposals took about .65–.79 / 1.75–1.83 GPU seconds per policy plus common setup. The more expensive part was Lean. The new panel's verification and confirmation took 10,468.40 CPU seconds in 244.14 elapsed. There were 116 verified candidate slots, 1,775 Lean errors, 157 empty or invalid slots and no timeouts. Simulated four-slot early exit required 889 calls for exact matching versus 886 for 11M seed 29 P. The timing difference at that scale is small compared with contention and training costs.

**Secondary readouts.** P reached 59–61 versus 56 lexical on the main 512 roots and 50–52 versus 49 lexical on the additional 512. The unadapted ranges were 60–61 and 49–53. Neither secondary comparison supports a consistent improvement from P over ordinary supervision. Changing which actions are available, as in E39, has shown more promise than adapting a model to rank these eight candidates. This is specific to local premise selection.
