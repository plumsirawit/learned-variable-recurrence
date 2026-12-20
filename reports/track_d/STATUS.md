# Track D · Closed 20 December 2026 at 23:45 UTC

**[Final report](FINAL.md) · [Science handoff](../handoff/engineering_to_science/2026-12-21_evidence.md) · [Reconciliation](evidence/reconciliation.json)**

E53, E57, E58, E59 and E61 complete. E61 reached six distinct training sites across four policies. No EI continuation. The 141 medium GPU tickets used 17.1898 of 28 hours. All 1,331 private artifact hashes passed. The queue exited, the GPU was released and Track D STOP is set. No E62, larger training, reserve access or new execution. Historical entries below describe earlier decisions.

## Historical status · 20 December 2026, 02:42 UTC


[Scope](README.md) · [Roadmap](ROADMAP.md) · [Ledger](ledger.tsv) · [Runbook](../../track_d/README.md)

**[24-hour assessment](interim_24h.md)** · [E20](scaling/pretrain.md) replicated the formal pretraining benefit for audited applicability at **both** widths. 38M C minus 11M C yielded −2 / +6 strict proofs across confirmation seeds. Continue data and multistep experiments at the current sizes. Defer 100–150M. [E25](scaling/lean_throughput.md) reduced full identifier replay time by 7.74× with identical outcomes.

## Baselines

* [Kimina pilots](baselines/kimina.md). Both 4/4 on easy Valid arithmetic with no additional wins. Mixed Valid @4 Distill 5/16, RL 6/16. At eight short draws 5 and 7 (Distill 6 with secondary grammar), four long 5 and 6.
* [All 244 Valid](baselines/valid.md). One draw per model verified 79 and 87. Eight symbolic tactics verified 94. Union 122. Expanding the syntax filter post hoc recovered 33 valid scripts, union 137. No published test replication or original training reproduction.

## Scratch students

* [Synthetic](training/graphs.md) recovery verified bit for bit. [Human imitation](training/imitation.md), [training supply](training/yield.md), [matched continuation](training/continuation.md) and [retrieval](training/incremental.md). Earlier 2.26M policies added no proofs over the combined automation and retrieval controls.
* [E5](scaling_plan.md). Longer 2.26M run beat the short 11.24M on calibration loss at similar estimated FLOPs. One greedy gain. [E6](training/context.md) short and long byte windows both 0/453 residual. [E7](training/curriculum.md) T closed five residual goals, J one. All simplifications. [E8a](training/cleanup.md) lost two T successes to unavailable postlude syntax.
* [E10](training/names.md) goal-name control 12/453 first call and 17 at four. [E12](training/replication.md) reproduced the direction on fresh sites.
* [Data v2](datasets/README.md) has 242,041 pairs, with the 501 reserves excluded by rank. [E9](training/diversity.md) control checks complete. More diverse fits queued. [E11](training/teacher.md) teacher files verified, training controls checked. [E13](training/terminal.md) found 3,880 double-verified complete human proofs. Matched continuation draws preflighted.

## Operations

3.1969 exclusive GPU hours completed. Shared target 65%, with the current turn held by science. Main reviewed through 3e38e60. No locked readouts, reserve work, model uploads, additional agents or main writes. No student distillation, expert iteration or RL started. Check shared and local controls before resuming. Current jobs in the private tmux namespace are direct (new 768-root panel), series (E9-E11 GPU and replay), study (E9 CPU) and confirm (E12-E13 pending release of prior tickets). Interim report due 20 December 02:44 UTC.

[D0-E4](baselines/cutoffs.md) frozen for 191 truncated cases, with a 900-second end-to-end checkpoint and equal per-case generation caps. The cutoff session waits for the series and confirm GPU steps to release the GPU. The CPU preflight reproduced the E3 secondary aggregates and checked prefix re-encoding. Keep the live queue, usage log and ledger distinct from projected work.

## 12:48 UTC · owner-prioritized scaling

[Capacity comparison](scaling/capacity.md) active. The earlier weak 11M results do not gate this 38.24M experiment. The v2 reference is first in the common queue behind the current science ticket. The full reference and all comparison tickets count toward four exclusive GPU hours. Twenty-four CPU tests passed. Independent controls are running, 512 reference actions aligned, 484 within the loss cap. The previous 768-root decoder path failure was fixed and resumed. Header audit found no affected accepted proof. The 100–150M gate remains closed.

## 13:51 UTC · both 38.24M matched-data fits complete

The large model trained twice on the full E9 T draw stream, 14,383,718 targets per fit, and reached about 147k nonpadding positions per second and 6.0 GB peak allocation. The four-hour investigation has charged 0.1904 hours for the reference and 0.4275 for the larger fits. A preregistered [pool-size interaction](scaling/diversity.md) additionally charges 0.1894 h for E7 T and will charge the E12 repeat. The 3,556-step arm is queued. All checks on the E14 controls passed. The main control union reaches 74/512 with a common finisher. Do not infer student ability from throughput or training loss.

## 15:06 UTC · paired 38.24M results

[Two seeds on 512 sites](scaling/capacity.md). At matched data, 11.33M proved 24 and 25 with a fixed follow-up, 38.24M proved 22 and 16. Held NLL improved by less than 1% at the larger size. At approximate matched 6ND the shorter 38.24M runs solved 11 and 4. The control union reached 74. Each full student added 3–7 beyond it. Replay rejected apparent self-referential closures. Additional open-state checks and a follow-up-only control are underway. No scale-up beyond 38.24M.

Total completed Track D usage 4.3190 exclusive GPU hours across all work. Scaling charge 1.3115 hours including v1, before the active doubled-budget fit. The main paired evaluation cost 6.52 CPU hours with controls. Latest upstream review 99242b5. The owner received a milestone submission through the host MTA.

## 16:04 UTC · doubled exposure and shared intermediate goals

The [24,000-step comparison](scaling/capacity.md) yielded 28 and 26 proofs for 11M and 38M. The latter had no gain beyond controls. The [second-step check](scaling/second_step.md) found four distinct neural wins across all eight checkpoints. A smaller-corpus contrast remains. [E9](training/diversity.md) and [E11](training/teacher.md) generation completed. Lean replay and the E12 replication are in progress.

## 16:09 UTC · supply and optimization sensitivity

The rate sensitivity checks the unselected three fits on CPU. The E12 repeat ticket cost 0.1899 hours, now included in the cumulative scaling charge of 2.1213 hours. The E11 scratch model reached 64 of 1,024 training sites and copied 48 of those actions verbatim. [E15](training/novel.md) targets 8,192 additional training goals outside the E7 file pool. The screened rollout queue waits for the completion of the intervening work. There is no teacher or self-training update yet.

## 16:49 UTC · optimizer sensitivity and teacher novelty

The alternative smaller learning rate flipped the seed 17 matched-data ranking to 26 versus 22 in favor of 38M. The interval includes zero. Repeat all three alternate rates at seed 29 before interpreting optimization sensitivity. [E11](training/teacher.md) verified 64 student and 69 teacher demonstrations with only one and five solves respectively beyond human and symbolic sources. Both clear the acquisition screen. E12 seed 29 gave 4 and 1 additional direct closures for T and J after automation, against eight from the first goal-name call. E13b training completed all six continuations. E14b first sweep complete. Main reviewed through 487d4dc including the updated three-run pointer handoff. Maintain the character reference. Completed Track D usage 5.9484 exclusive hours overall, 2.5510 charged to the medium investigation.

## 18:08 UTC · supervised controls and sampling extension

The matched human action-length and tactic-head control tied or beat verified oversampling on [both continuation seeds](training/terminal.md). A larger training pool [increased eight-slot coverage](training/diversity.md) on E9's seed 17. An [additional sampling check](scaling/sampling.md) will compare the capacity arms against an identifier slate and independent repeats. The paired smaller-pool readout encountered an intermediate checkpoint and failed closed. The evaluator now requires each final step before any phase starts. Both smaller-pool seeds finished training. The E14 charge is 2.8076 hours including the entire E9 draw ticket. The live D0-E4 chain takes separate turns. Main reviewed through 559650b and the preliminary search handoff.

## 18:35 UTC · corpus and training objective

[E16](datasets/external.md) surveyed 161,684 pinned external rows, preserving environment and license distinctions. Local Lean independently accepted 182 narrow ports. No external rows enter training. [Literature and extraction](training/bottlenecks.md) motivated supervised proof bodies and kernel dependency prediction plus a formal language treatment. [E17](training/recipes.md) froze paired schedules before fitting, still subject to the four-hour cap. A CPU interruption test matched parameters and diagnostic probes after restoring within stage one and at the optimizer reset. The D0 cutoff series and pre-registered E15 train rollouts retain their places in the shared queue.

## 19:04 UTC · local verification restored

Docker works on Ribeiro without a host policy change. The [separate proto worktree](datasets/checker.md) provides one-shot and bounded import-reuse modes, including a per-command diagnostic fix for the local Lean frontend. The six stratified scalar cases gave identical outcomes in direct, one-shot and worker checks. The [next-cycle cost model](datasets/next_cycle.md) separates text throughput from actual verification. [E17 context results](training/bottlenecks.md) favor 384 over 128, with very little aggregate effect from extending to 448 on short actions. CPU measurement of within-training-pool generalization continues. No medium student beyond 38.24M. The E14 and E17 cumulative charge is 3.1854 exclusive hours before the pending sampling and curriculum turns. Overall completed usage is 6.8107 hours. Main reviewed through 6d4d5fa, with [panel overlap and checkpoint reuse](../handoff/engineering_to_science/2026-12-19_science_v2.md) communicated to science.

## 19:57 UTC · pilot verification and exposure

Independent AdamW tuning is material. At .0003, 38M led 11M by four and eight proofs. At .001, it trailed by two and nine on the same 512 development roots. The [exposure audit](training/bottlenecks.md) found lower unseen v2 loss alongside a growing gap on observed pairs. [E18](datasets/port_pilot.md) reported 151 accepted local ports from 256 screened scripts, with 16/16 repeated successes in fresh one-shot containers. Additional native checks are running. The owner restored Drive visibility. No archive transfer is needed for the current pilot. E14 charge is 3.3865 hours. About 2,062 seconds remain for E17 after the guard reserve. Track D completed 7.9134 hours overall before the final D0-E4 restart turn. Upstream science reviewed through 2154a4f.

## 21:04 UTC · curriculum fits complete

[All six E17 fits](training/recipes.md) completed. The 11M action-only, mixed and pretrained recipes yielded 30, 29 and 65 audited applicable actions on 512 sites. The 38M Lean evaluation is running. Larger T showed a width-dependent activation gap from initialization, and fan-in correction by itself increased the gradient norm. The combined size investigation consumed 3.7879 exclusive hours. Overall completed Track D usage before D0-E5 is 8.9268 hours. [E19](training/density.md) will test the effects of target count and formal source diversity at 11M. E18 native replay has confirmed all 151 accepted ports, subject to the [environment and data restrictions](datasets/port_pilot.md). Upstream reviewed through bdedb0e.

## 22:43 UTC · eight slots and exposure controls

[E14d](scaling/sampling.md) shows weak matched-data gains at eight attempts and a clear penalty for fewer 38M updates. [E17](training/recipes.md) finished all twelve stage and final evaluations. Stage-one mixed supervision produced no verified multiline responses. E15 S29 provisionally meets the acquisition gate and S17 does not. E19 training started under the shared lock. Completed Track D usage was 9.5438 hours including the second uniform Distill draw, with 3.7879 hours charged to the medium investigation before E19. The [joint study](scaling/joint.md) now excludes supervised goal prompts from its 48.97M-position mixed pool. [Larger pilot assessment](scaling/pilot_assessment.md) recommends deferral. No change to the protected sets or 72-hour deadline.

## 20 December 00:10 UTC · density replication completed

[Two-seed E19](training/density.md) found 65/74 audited applicable actions after formal pretraining versus 30/45 with imitation alone. Subsampling the formal labels to match action counts gave 25/43 and repeating a quarter of the formal source gave 50/54. The 11M pretrained policies supplied 2/5 new proofs beyond automation. [E15](training/novel.md) found 16 new training roots beyond human, identifier and four fixed actions across 24,576 generator attempts. Keep RL deferred. [Kimina two-slot coverage](baselines/four.md) was 107/119 Distill/RL, 129/135 with automation. The E20 rate grid started. Completed spend before its first ticket was 4.1964 of 12 exclusive medium hours and 10.5789 hours overall. Upstream science reviewed through ec32f29. The final S3 handoff supports independent restart controls at matched call count.

## 20 December 01:21 UTC · full Ribeiro availability

The owner moved science to Swart and lifted earlier CPU and memory limits. Maintain the common GPU lock and all existing research budgets. [E25](scaling/lean_throughput.md) increased fixed-panel replay throughput from 2.27 to 10.56 checks/s without a changed verdict. [E26](datasets/tau_order.md) confirmed 361 additional named theorems twice locally. The 154k positions are too few to materially extend pretraining. Keep the data separate. E20 seed 17 at selected rates recovered 12 verified 38M pretrained sites relative to .001, with one new strict success beyond automation. Confirmation is running. Reviewed upstream through 4bf17b7.

## 20 December 02:42 UTC · First day

See the [interim assessment](interim_24h.md). [E27](scaling/prospective.md) confirmed the applicability pattern on 512 additional sites. Larger C gained four and five strict proofs, with one and zero extra beyond automation compared with smaller C. [Three Kimina draws](baselines/four.md) reached 117/127 on Valid. E21b confirmation is active. Completed usage 13.2805 GPU hours overall and 5.6878 of 12 medium. Latest science review through 1dd577e. No authorization change.

## 04:15 UTC · Recovery, width and baseline depth

[38M recovery](scaling/recovery.md) finished with exact phase and final model, optimizer and RNG state under deterministic GPU execution. The default path showed differences at step one, before checkpoint interruption. [E21b](scaling/width.md) improved activation alignment and clipping but failed to improve applicability or strict verified coverage on confirmation. Retain standard AdamW. [Kimina local coverage at four](baselines/four.md) reached 117/129, rising to 136/141 with automation. The fourth draw added zero and one proof to the respective automation unions. [E6](baselines/depth.md) will pilot batch 32 after E23 training. E24 has started. Completed GPU usage through E28b was 14.6898 overall and 5.9132 cumulative medium hours.

## 05:14 UTC · Matched proof search

[E24](scaling/restarts.md) favored dense formal pretraining consistently at matched unique Lean calls, with no reliable pretrained width ordering. Rerouting half of the attempts to the supplied second state gave zero to three fewer solves on the conditional panel. [E29](datasets/kernel_text.md) added 44.35M positions in distinct blocks from existing mathematical declarations. The [fixed and expanded](scaling/kernel.md) training schedules passed independent reconstruction. E23 is running. Completed spend through the first 38M E23 pair is 15.6187 GPU hours overall, 6.8421 medium. Science reviewed through 134ba54.

## 06:19 UTC · Exposure and diversity

[E23](scaling/joint.md) completed all twelve main fits. More exposure to the same C pool improved applicability in all four pairs. Expanding mixed block diversity at fixed exposure improved action loss but produced one to ten fewer strict completions per pair. A second panel is in verification. E6 is sampling, with E29b and the E23 matched padded compute extension next. Completed usage through E23 main is 16.6147 GPU hours overall, 7.8381 medium and 239.04 recorded CPU hours.

## 06:29 UTC · Development sensitivity

[E27](scaling/prospective.md) completed the E23 main replication. Repeated exposure again improved applicability, while the four losses in broad versus narrow proof counts did not replicate consistently. [E30](scaling/curriculum_search.md) is scheduled to compare both streams of eight attempts for every E23 and E29b policy against common controls. Completed usage 245.65 reported CPU hours, 16.6147 GPU hours overall, 7.8381 medium. No additional evaluation splits opened.

## 07:19 UTC · Reference-assisted actions and data planning

[Human identifiers](scaling/action_support.md) supplied to simp added 62 strict proofs per panel over automation, versus 5 / 4 using only the subset visible in the model input. This diagnostic uses reference labels. [E33](scaling/local_retrieval.md) tests deployable earlier-file retrieval. [E31b](datasets/definitions.md) puts distinct dense input supply for the proposed 12,000-step tail at 75.17M before final effectiveness selection. The larger pilot remains deferred. [Kimina](baselines/depth.md) reached 117 / 133 on Valid at five draws, with eight queued. E29b first pair completed. Completed spend 17.6695 GPU hours overall, 8.0011 medium and 252.63 recorded CPU hours. Science review through 134ba54.

## 07:55 UTC · Local context

[E33](scaling/local_retrieval.md) added 38 / 22 development proofs over the 74 / 75 symbolic controls by using earlier declarations from the same file. Recency was competitive with header similarity. All 618 distinct successes compiled again with fresh suffixed names. The post hoc E24 control union now covers 114 sites and absorbs most neural additions. [E34](scaling/prefix_ranking.md) asks whether a student can save Lean calls by ranking the fixed recency slates. Both E29b 38M pairs finished. Completed usage 18.4202 exclusive GPU hours overall and 8.7518 medium. No new science handoff on main through 134ba54.

## 08:54 UTC · Matched training and useful ranking

[E23 long](scaling/joint.md) recovered predictive quality at 11M and gained one to four proofs relative to 38M broad across panels, with 49% higher elapsed training time. [E29b](scaling/kernel.md) shows a width gap in applicability but an uncertain kernel curriculum effect on proofs. [E34](scaling/prefix_ranking.md) improved first-slot coverage on both panels across all twelve models at roughly the same verification calls, with no clear width winner. E34b negative controls and E30 sampling are in progress. Completed usage 19.1424 GPU hours overall, 9.4740 medium and 285.61 recorded CPU hours.

## 09:51 UTC · Stronger control and supervised adaptation

[E35](scaling/lexical_ranking.md) showed that exact name matching in the goal closes most of the first-slot gap to E34 at very low CPU cost. [E36](training/local_supply.md) found 111 training roots in 2,048 with a verified alternative outside both plain controls and a failed competitor. All 129 qualifying successes passed the independent check. Complete the 16,384 training-root inventory. [E37](training/local_policy.md) is queued behind it and D0 draw eight, conditional on data checks and the GPU guard. E30 generation took .9008 exclusive hours with CPU verification in progress. Total completed GPU hours 20.0432, including 10.3748 medium. Science reviewed through 134ba54.

## 11:00 UTC · External dependency pilot

[E38](datasets/tau_closure.md) passed both independent builds for seven two-module Tau Ceti closures. Counting only new targets adds 51 theorems and 28,243 code positions. This small, selected sample stays quarantined. E36 has passed the halfway point on training roots and E30 has completed both first streams. Kimina through draw six reached 119 Distill and 135 RL on 244 validation problems. Completed usage 20.9642 exclusive GPU hours overall, 10.3748 medium, 348.66 recorded CPU hours. No change on main through 134ba54.

## 12:29 UTC · Resource reconciliation and full Valid pass at eight

[D0-E6](baselines/depth.md) reached 123 / 138 of 244 on Valid and 141 / 148 with automation. [D0-E7](baselines/budgets.md) found 119 / 131 at three hours using only draws after the checker freeze. The 64-site extension to 16 waits for the E37 GPU turns. [E39](scaling/premise_groups.md) and [E40](training/pair_control.md) add symbolic and linear ranking controls. Main reviewed through 23f8b1a.

At 06a4333 the SHA-256 audit matched all 877 unique files across 886 manifest entries (45,332,681,593 bytes). The ledger charge distribution matched the 79 completed Track D tickets one for one by amount including repeats. No overlapping Track D intervals. D0 consumed 11.3990 exclusive GPU hours, D1 11.4024, medium 10.3748 of 12, E6 3.65 of 9. CPU totals are partial. The 385-row snapshot records 351.36 CPU hours with D1-E0-control unmeasured and unfinished verification excluded. Audit via `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.ledger_audit` after reconciling any new GPU tickets. The initial audit parser rejected the missing CPU value. The corrected audit lists unmeasured rows separately.

## 12:45 UTC · Sampling after longer exposure

[E30](scaling/curriculum_search.md) found small width gains after repeated formal exposure. The 38M − 11M matched-call counts were +1, +8, +8 and +5, each interval spanning zero. Fixed eight-slot differences were 0, +4, +5 and 0. Only one to four new proofs per 38M run remained after E33. [E41](scaling/replicate_search.md) is queued to check the exposure result on the additional 512 sites with a fixed call limit. E36 produced 940 candidate training pairs before confirmation. E37 outcomes remain sealed. GPU accounting unchanged since 12:29. All 87 Track D CPU tests passed using explicit module names after discovery failed on the namespace package.

## 13:11 UTC · Resource conflict outside project

The first E37 ticket stopped at 12:48 UTC before CUDA initialization. A different Unix account had a GPU workload on Ribeiro. E6 was already complete by 12:26. No interference or contaminated timings. Count .0005 hours against all applicable totals. The launcher now waits outside the shared lock with 120-second intervals while occupied, then uses the original lock and guards. No change to the deadline. Owner notified. E36 and E39 are complete and E40 scoring is frozen. E37 outcomes remain sealed. Total 22.8019 exclusive hours, 10.3753 medium.

## 14:15 UTC · Device released after readiness request

The owner relayed that the other user's GPU jobs have a voluntary handoff wrapper and requested a release signal. After confirming the same account, process and ample free memory, a single readiness check retained an empty CUDA primary context under the ordinary project lock. No GPU kernel, training, evaluation or process signal. The other process disappeared from NVIDIA's GPU list within 20 seconds. Our check immediately released its context. At 14:15:22 UTC the GPU showed 0 MiB in use. This timing is consistent with demand detection. It does not prove the trigger or tell us whether the other job paused or finished. Keep all workload and lock checks unchanged. This specific permission does not extend to other users.

The 23-second lock interval is conservatively charged as .0063 medium GPU hours despite making no benchmark measurement. Total charges 22.8082 including 10.3816 medium. E43 dependency retrieval reached .640 MRR versus .570 by recency on conditional held-out training sites. E42–44 CPU work continues. Main reviewed through b884251.

## 14:31 UTC · Primary adaptation readout

[E37](training/local_policy.md) ran uncontended after Ribeiro's release. Exact matching, the [12-feature CPU control](training/pair_control.md) and the best neural selectors all reached 33 first-slot successes on 256 fresh sites. Training comparisons improved while proof utility remained limited by candidate coverage. [E44](scaling/state_retrieval.md) yielded two additional mixed-policy completions with state feedback on the earlier main panel, only one additional beyond the enlarged portfolio. D0 draw nine is running. Completed GPU charges through E37 are 22.9766 overall and 10.5500 medium.

## 15:38 UTC · Proof supply and action representation

[E42](training/group_supply.md) added 342 distinct paired training prompts, bringing the union to 1,282, for 63.5 incremental CPU hours. [E43](training/kernel_retrieval.md) improved earlier theorem selection on a conditional training-file holdout. Using apply added 4 / 9 sites beyond an enlarged local simp portfolio. [E44](scaling/state_retrieval.md) found only one / zero net gains beyond the broad union from conditioning mixed search on the changed state. [E45](training/visible_names.md) recovered 3,571 sites with a missing human argument. [E46](training/context_generation.md) will test whether those inputs help verified free generation. Main reviewed through 095db41. Completed tickets sum to 24.0862 GPU hours, including 10.5500 medium. Depth draws after eight will enter the ledger on full stage reconciliation. CPU ledger 605.60 hours through E42–45 and E46 preflight.

## 16:15 UTC · Owner amendment

Medium allowance raised to 28 cumulative exclusive GPU hours. The 58 earlier charges total 10.5500 hours including the abort and readiness check. Remaining 17.4500 before guard reserves. No budget reset. Deadline unchanged at 22 December 02:44 UTC, operational cutoff 02:39. Training above 50M is excluded. The next owner assessment is planned for 21 December around 08:00 CET.

## 16:29 UTC · Resource reconciliation and live search

The 28-hour runtime and audit guards agree. A pre-E41 snapshot covering 105 completed tickets and 447 ledger entries reconciled 24.9325 total GPU hours, of which 10.5500 are medium and 5.6059 are separately capped D0 E6. CPU receipts total at least 608.33 core-hours through that snapshot, excluding two previously unmeasured entries and work in flight. All 989 distinct manifest paths matched, 50,643,894,657 bytes. Oversized student allocation is blocked before creating weights. The amendment passed 107 tests.

[Kimina Valid](baselines/depth.md) stopped at 16 draws on the frozen 64. E41 and E46 follow. [E47](scaling/integrated.md) is running a retrieval-only search concurrently on CPU. Its first six-action expansion at seed 29 reached 196 / 1024 verified roots, leaving 556 with distinct states on the frontier. [E48](training/oracle_names.md) and [E49](training/type_context.md) preflights established 227 comparable name interventions and 901 development sites with earlier theorem snippets.

## 16:47 UTC · Expanded supply and symbolic reference

The two E41 generation tickets used .2487 hours in total. CPU verification continues during E46 fits. [E47](scaling/integrated.md) reached 214/1024 on its first symbolic search and 227 with the second independent ordering. [E50](datasets/subterms.md) recovered 135.67M dense subterm positions. The combined candidate pool reaches 210.85M positions but about 45% of all new 32-position windows are already present in the earlier pool. [E51](scaling/obligations.md) will replace whole terms at fixed distinct block count and identical exposure. Keep all pilot decisions conditional on measured proof yield.

## 17:30 UTC · Confirmation and oracle diagnostic

[E41](scaling/replicate_search.md) confirmed the positive exposure direction on the additional panel at 38M. Matched Lean calls yielded +4 / +8 / +4 / +8, with all file intervals including zero. At eight slots the width difference on repeated C averaged +2.75 of 512. [E48](training/oracle_names.md) found a .156–.160 nat reduction with a relevant earlier human argument versus a matched decoy. All four models benefit similarly. These privileged inputs were used only for likelihood. [E46](training/context_generation.md) finished both generation streams including recovery of a receipt lookup failure. Verification continues alongside [E47](scaling/integrated.md) child sampling.

## 18:34 UTC · First integrated readout

* [E46](training/context_generation.md) finished. Earlier names improved eight-slot coverage in 15 of 16 paired runs. There was no improvement beyond the wider symbolic portfolio in aggregate.
* [E47](scaling/integrated.md) verified 227 symbolic, 232 at 11M and 235 at 38M on 1,024 sites. Only +3 at the larger width, interval −0.47 to +1.03 percentage points. Each width added 20 from feedback. [Handoff](../handoff/engineering_to_science/2026-12-20_integrated.md).
* [E51](scaling/obligations.md) finished all four fits and passed the optimization safety check. CPU replay continues. [E53](scaling/exposure.md) has started with two independently reconstructed, nested training pools. An earlier audit filename was restored from backup and its hashes checked. [E52](scaling/pilot_assessment.md) remains arithmetic only. No pilot above 50M.

## 18:41 UTC · Subgoals and alternative proof supply

* [E51](scaling/obligations.md) increased strict success against whole terms by +2 / +9 at 11M and +4 / +2 at 38M, with no increase in additional wins at 38M. The width difference varied from +14 to +2. The long mixed E53 comparison continues.
* [E54](training/postlude_supply.md) found only two additional training roots after matched retrieval, human and heuristic failures. Stop this acquisition at the pilot. No RLVR.
* [E55](scaling/branching.md) is checking how accurately a single Lean elaboration can test all alternatives at a node. No proof credit without clean replay. Reviewed main through aa18e9d. The science team is running recurrence searches independently.

## 18:48 UTC · Verification and supply

[E55](scaling/branching.md) cut wall time 1.86× on a fresh search slice, retaining all known closures. Some intermediate states fail clean elaboration. Use only for screening. [E56](datasets/strata.md) projects 32.90M screened lexical positions in five subjects or 2.97M from modules without Tau imports. No new external training. [E57](scaling/deferred.md) will compare both E53 widths and pools with independent restarts, invoking generation only after four symbolic misses. It waits for the preceding fit and sample receipts. All 123 CPU tests passed.

At 18:42 UTC the snapshot audit reconciled 137 completed Track D tickets, 12.5368 medium GPU-hours of 28, 5.6059 D0 depth hours of 9, 26.9193 hours across all categories, 2,574,746 measured CPU seconds and three unmeasured control or interrupted records. 1,128 private files totaling 61,936,687,135 bytes passed their hashes. The next E53 training turn was in progress and is excluded.

## 20:29 UTC · Type contexts and first longer pair

[E49](training/type_context.md) real snippets improved matched human likelihood in all eight comparisons. Eight-way verified counts changed by −9 at 11M and +4 at 38M summed over the same 1,024 roots and two seeds. All matched-call intervals include zero. Keep earlier names as reference. [E58](training/label_control.md) will test the contribution of verified action replacements relative to same-prompt human supervision and uniform human sampling.

[E53](scaling/exposure.md) seed 29 main plus additional results were 70 / 72 strict successes for 11M compact / broad and 68 / 57 for 38M. The larger broad model achieved the lowest action holdout NLL (.6024) despite the lowest proof count. Wait for seed 41 and the E57 search before interpreting the width difference. Dense-to-action calibration worsened briefly on broad data at both sizes.

## 20:45 UTC · V3 and student selection

[E60](datasets/goedel_v3.md) reconciled 998.92M released training positions with 571.72M assistant-loss tokens and only 1,204 task IDs. Of 1,164 groups 163 passed preliminary flags. The limited extractor found no whole proof tail fitting the action budget on those groups. No V3 proof credit or training. Prioritize [matched local procedures and adaptive selection](training/distillation.md). [E61](training/fresh.md) is screening training failures for fresh stochastic student sampling without touching E54 roots.

[E59a](scaling/transfer_rate.md) seed 29 broad increased from 12 to 40 strict completions with supervised action training at 11M and 15 to 26 at 38M. Both policies improved. The larger policy's smaller increase merits the registered optimization control.

## 21:19 UTC · Decision review

Adopted the owner’s [three deliverables and proposal criteria](ROADMAP.md). [Marginal decision ranking](decisions.md) places fresh acquisition and multistep yield first. Keep the registered dependency order and stop repeated local variants. Six E53 fits completed. Reviewed science through 4d7aa1f and incorporated historical exposure in the [independent confirmation design](confirmation.md). The [1B budget](scaling/campaign.md) illustrates 837–2,599 exclusive GPU hours, conditional on supplying 5–10B distinct positions and sufficient replayable labels. The current pool and historical additional teacher yield fall well short. No larger model, new experiment or independent evaluation authorized.
