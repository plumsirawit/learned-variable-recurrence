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
