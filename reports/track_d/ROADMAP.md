# Track D · Decision roadmap

**Closed 20 December 2026 at 23:45 UTC.** [Final report](FINAL.md). The owner-directed closeout is complete. Prior operating permissions and queue instructions below are historical. Do not resume work without renewed owner authorization. Keep all protected evaluations closed.


## Owner direction · 20 December 2026, 21:13 UTC

Finish the registered work through E61. The current cycle ends 22 December 02:44 UTC. The 28 exclusive medium GPU-hour allowance includes all prior charges. No additional experiment, 114M training, reservation, external release, agent or protected evaluation is activated here. The allowance is a ceiling. The historical entries below record successive research decisions.

## Three deliverables

| Deliverable | Decision and evidence | Exit condition |
|---|---|---|
| 1. Findings possible on current resources | Establish how supervision, proof checks, context, width and feedback change verified utility per unit of cost. Preserve conflicting evidence and report selection history. | Reproducible internal manuscript material, paired results and failure analyses. Label repeatedly used development data exploratory. Prepare [fresh confirmation](confirmation.md) on paper. Publication needs separate approval. |
| 2. Validated 100–150M demonstrator | A bounded capacity test can reveal a ranking reversal as the model becomes able to use longer actions or richer context. No requirement to surpass automation at 11M or 38M. | Separate owner authorization, tested memory and throughput at target shape, matched 38M controls, two seeds, verified proof replay and recovery, and a defensible decision to continue or stop. See [pilot design](scaling/pilot_assessment.md). This remains an unvalidated proposal. |
| 3. Competitive 1B scratch prover | Determine whether a funded data and compute programme can deliver verified theorem success within a declared serving budget. Track random initialization and use of teacher supervision as separate properties. | Independent corpus and compute allocation, end-to-end rehearsal, licensable lineage, preregistered comparison and clean independent confirmation. See [resource scenarios](scaling/campaign.md). No assurance of competitiveness or authorization to train or release. |

## Required decision record for future proposals

1. Specify the engineering choice or scientific conclusion that changes on each outcome. Name the cheaper control, the smallest informative effect, and the condition to stop. Explain how the decision changes allocation to the demonstrator or 1B campaign.
2. State why the mechanism might transfer or reverse ordering at larger capacity, longer exposure or higher search budget. Identify the measurement that could distinguish those explanations.
3. Estimate incremental exclusive GPU-hours, CPU verification, acquisition and unique examples. Rank expected decision value per GPU-hour while showing absolute CPU and data bottlenecks. Prior investment is sunk.
4. Freeze families repeatedly tied by symbolic or linear controls. Reopen only with a documented material change in supervision, data diversity, capacity, representation or objective. A new seed or slightly different optimizer alone is insufficient. Continue to measure inexpensive controls.
5. Keep all locked data and reserves closed. Record how earlier development and benchmark exposure constrain the claim. Define a fresh confirmation strategy and provenance checks before selecting candidates.

## Current allocation

Finish E53 and its registered E57 multistep readout, E58 controlled label transfer, E59 checkpoint transfer, and E61 fresh acquisition. Prioritize decisions about adaptive supervision and verified teacher procedures on fresh evidence. Defer any further implementation to a decision record and appropriate authorization. The current controls remain part of measurement. Repeated local ranking, header-length and architecture variants have no place in this queue.

## Historical D0 and D1 decision order


1. D0-E0. Instrument the four shortest miniF2F Valid files (bytes, filename tie break). This deliberately easy stratum checks whether each 0.6B model can return extractable, independently checked proofs within 1024 generated tokens. One sample, seed 17, FP32 CPU, batch four, temperature 0.6, p 0.95, k 20, EOS as shipped. Use the individual card system texts and formal-only input ending in by. Compare bare norm_num, decide and their union. Count all files. Success means at least one verified model output and accurate attribution of failures. Preserve zero results.
2. Expand to a deterministic mixed validation panel. Separate prompt, runtime and budget changes. Measure prefixes 1/4/8/32 only as affordable. Freeze time, token and verification budgets before any test proposal. Keep locked sets closed.
3. D1-E0. Can a random dense causal decoder generate complete proof terms for small implication graphs? Measure exact witnesses and independent Lean replay by depth against graph traversal. Check interruption recovery. Use disjoint instances, paired seeds, and disclose template reuse.
4. D1-E1. Build train-only human proof supervision from positively identified eligible files. Check corrected prefix states, contamination, rights and a held-out development panel. Compare continued imitation with verified expert iteration only once successful diverse trajectories exist. Log rejected attempts, teacher, search, checking and update cost separately. Consider GRPO only after a usable reward density and a continued imitation control. Defer evolution strategies pending a competitive budget estimate.
5. Scale only after measuring end-to-end yield. Match data and estimated training FLOPs in separate comparisons with identical tuning opportunities. Include embeddings. Keep the medium-scale gate in Section 0 closed pending evidence. Report at 24 h and close by 72 h.

D1-E0 initial screen uses 1,200 updates, batch 32, peak lr 0.001, seeds 17/29/43. Force a restart after step 300 on seed 17. Sample 12,288 training strings with replacement. Score 32 development instances per path length at completion. The target is the sequence of edge identifiers in a nested application term, including an end symbol. All problems have the same seven-node chain topology. This probes copying and composition within a template. A traversal control should saturate.

D1-E1. CPU screen on human Mathlib traces, no external teacher. Sample 4,000 × 16 training pairs with replacement. Compare 192 and 64 trailing UTF-8 bytes of context at matched examples (separate FLOP accounting). Keep complete tactic targets ≤63 bytes. Start at seed 17, lr 0.001. No retrieval. Score greedy first tactics on a fixed hash-ordered project dev panel using original source prefixes against cheap fixed tactics. Count all failures. Only expand if verified gains or specific diagnostics justify it.

D0-E1. Freeze 16 other Valid problems in ascending SHA256(filename) order. Four samples per checkpoint per problem, 4096 generated tokens each, same card-specific formal-only prompt and sampling, seeds 17 + batch start. Single-process BF16 under v1, four problems per batch. Sorted prefixes @1/4. Keep the restricted verifier and separately count unscored unsupported bodies. Compare with norm_num and decide. No test readout.

D1-E1 dev freeze. First 96 eligible roots sorted by SHA256 of sorted-key JSON from the project filtered dev list. Require a direct, simply parsed lemma or theorem header and a top-level by proof. Keep exact prefixes and count all compile failures. Single greedy action, 64 decode steps, restricted syntax, no repair. Compare rfl, simp, grind, aesop individually and their union. Cost is unmatched. Independently compile every accepted candidate from source through its original statement and audit axioms. Training targets can be intermediate steps, so this measures one-call closure only.

D1-E1a exploratory diagnostic, 03:08 UTC. After seeing the aggregate controls and some generated tactics, before scoring constrained policies, ask whether a decoder can select a closer from the same four fixed tactics. Rank exact sequence log probabilities including EOS. Compare top 1/2 to best fixed hindsight subset of equal size, each fixed single, and the mean over nonzero cyclic permutations of selected slates across goals. Reuse the existing verified outcomes, no new claims about wall time. Diagnostics only.

D1-E2. Train-only yield screen following zero closures on D1-E1 long-context dev. Select 1,024 distinct eligible first goals in the screened train pool by deterministic file/line hash, retaining only direct theorem headers. One greedy student attempt plus each of four independently verified symbolic attempts. Record exclusive solves, repeated actions, verification and rejection costs. Human trajectories were previously available to the student. Treat fixed tactic wins as symbolic supervision. If fewer than 50 student wins or fewer than five distinct successful tactics, defer standalone self-training and RL. This is a pilot sufficiency rule, not a general threshold.

D1-E1b. Equalize weight per action by averaging token losses within each action before averaging over the batch. Both reductions include EOS. Repeat the 192 and 64 byte experiments with identical initialization, sample order, training budget and evaluation. Rationale from the initial greedy outputs and prior-heavy constrained scoring. Compare independent one-shot closures and compute at each window. No hypothesis test on this exploratory panel.

## D1-E4 · incremental coverage on fresh development roots

Motivation. Symbolic supervision results through E3 mostly imitate the cheap portfolio. Before increasing parameter count or moving to reinforcement learning, check whether extra draws offer gains once those tactics are exhausted. Use the next 192 eligible dev roots after the 96 in E1, same file and statement screen. This is a new diagnostic panel by root, not an independent file split. No test or reserve access.

1. Compile aesop and grind independently on all 192. Credit their union to every strategy.
2. For every remaining root budget eight more one-action slots per method. Methods are a fixed list (simp, rfl, omega, linarith, ring, fun_prop, positivity, norm_num), lexical retrieval of unique accepted human tactics by token-set Jaccard and each E3 checkpoint H/M/S at continuation seed 17. Use the same sampling seed per root, eight parallel draws, temperature 0.8, byte vocabulary, 64 steps. No replenishment for duplicate, malformed, unsupported or empty samples. No teacher or test access. Charge repeat attempts. Count timeouts and uncheckable roots as failures.
3. Report new verified proofs after the common prefix, exclusive gains over the union of both non-neural methods, measured CPU costs and verification seconds. Match attempt slots, no matched wall-time claim. The fixed arm is intentionally simple and retrieval gets the same training corpus. Log independent CPU and Lean costs. If there are no unique gains, diagnose coverage and proof length before scaling the same recipe.

D0-E1b post hoc verifier amendment. All 72 completed outputs were outside the pilot grammar. Preserve original results. After reviewing the completed scripts' token inventory, permit only the reviewed mathematical syntax and tactics, reject forbidden methods and rebuild the original declaration from source. Run independent cold checks twice for each accepted script. Same frozen draws, costs reported separately. No further generation or test access.

## D0-E2 · short versus long on the same mixed validation panel

E1 showed 56/128 length cuts. Preserve E1 as the first half of a short-sample comparison. Add four independent draws with seeds 1017 + batch offset at 4096 tokens and measure prefix @8 over eight total draws. Compare with four draws capped at 8096 using seeds 17 + offset as in E1. Limits per theorem 32,768 vs 32,384. Check common prefix identity where possible, no pooling of short and long draws. Use the E1b grammar unchanged as the first readout. Report unsupported scripts, time, total tokens, overlap and cost per incremental solve beyond norm_num and decide. A matched cap is not a matched measured wall time. No tests, no correction turns.

## D0-E3 · expanded local validation

Freeze before sampling. Evaluate every one of the 244 miniF2F Valid files including previous pilots. Separately report the 224 remaining roots. Use one new independent draw per checkpoint per root. Batch 16 problems sorted by SHA256 of D0-E3/filename, seeds 20261219 + offset, cap 4096, E1 BF16 settings. Charge full batches and keep version errors in the denominator. Compare norm_num, decide, linarith, omega, ring, aesop, grind and nlinarith, with union, paired gains/losses and raw timings. Include setup and CPU checking. A per-root time-matched comparison remains separate.

Primary conservative verification uses the expanded E2 vocabulary plus identifiers already in the original problem, simple local identifiers, safe common arithmetic tactics and punctuation. Never execute generated commands or headers. Retain original statements and imports, audit named axioms, cold-compile accepted proofs twice. Log failures. Maintain a separate post hoc sensitivity track if the primary grammar excludes completed outputs. This is development validation only. Do not open test or label it original-protocol reproduction.

## Next decisions · 19 December 09:44 UTC

1. Finish the file-stratified [E12](training/replication.md) and [E9](training/diversity.md) comparisons. State which of the name-based wins are exclusive, whether a second paired seed agrees, and how many verified roots remain beyond the stronger union. Quantify CPU replay and sampler failures.
2. Use the [E13 human terminal inventory](training/terminal.md) as a direct whole-proof reference. Compare matched continuation arms before using [E11](training/teacher.md) rollouts. Keep training-distribution supply and validation utility separate.
3. D0 single draws were length-limited. Freeze the secondary vocabulary for prospective work. Compare a staged automation-first budget with generation on every root. Measure wall-time matching separately from equal capped draws. Keep all work on Valid.
4. Reassess a 30–50M comparison only with a measurable endpoint and equal tuning budgets. The current one-seed greedy character difference alone is too small to justify the medium-scale gate. Interim report due 20 December 02:44 UTC.

## Updated priority · 19 December

The owner decision supersedes item 4 above. Run the [11.33M versus 38.24M investigation](scaling/capacity.md), including symmetric tuning, paired seeds, the triggered doubled-budget fits and [data-pool contrast](scaling/diversity.md) within the four-hour allowance. Compare the separately compiled open states and the new skip sensitivity alongside proof yield. Continue the existing validation, teacher and student work in the same bounded cycle. No change to the 100–150M requirements.

## Corpus priority · 19 December 18:35 UTC

1. Complete the existing alternative learning rate and independent draws. Measure context sensitivity, optimization and transfer in the [paired curriculum screen](training/recipes.md). Keep all added paired fits inside the same four-hour cap.
2. Quantify the [external survey](datasets/external.md) and budget storage, processing, Lean replay, pretraining and validation at measured rates. Keep benchmarks out. Document the exact access or execution setup required before broader use.
3. Finish E15 acquisition, measure diverse verified alternatives and compare to inexpensive human imitation before spending on policy optimization. Maintain the D0 time and token comparisons. Prepare the interim at 02:44 UTC on 20 December. No authorization change for larger students.

## Following the curriculum screen

Finish the 38M and intermediate checkpoint readouts. Preserve the reference family and keep the size investigation within its existing charge. Use the [single-size label and diversity controls](training/density.md) to separate prompt supervision, repeated source blocks and packed action streams before considering a much larger corpus. Keep new downloads quarantined. Inspect E15 verification yield before choosing any teacher or self-improvement continuation.

## Cumulative budget amendment · 19 December 21:12 UTC

The [owner amendment](README.md) supersedes the four-hour ceiling and earlier closure of size experiments. Charge E19 in full. The common usage log currently records 3.7879 hours for this investigation. The new guard leaves 29,413 usable seconds after teardown and rounding reserves. This is a ceiling, with no target consumption. Give E19 the next two Track D turns after the currently queued D0 draw. Maintain one FIFO ticket at a time and let the baseline series resume after both release. The original post-E5 waiter skips completed arms.

1. Complete E17 and E19. Repeat formal pretraining at both sizes with equal learning-rate grids, within-size calibration and fresh paired seeds. Audit held-out performance, proof transitions and cost per extra proof against cheap controls.
2. Check whether width affects the optimizer and tied readout beyond the observed first-batch scale difference. Couple a small diagnostic to a principled control. Measure the effect against the best conventional AdamW reference.
3. Separate additional unique source from extra passes on identical examples, using the existing screen before opening more sources. Keep the external corpus quarantined until eligible. Compare fixed exposure with matched padded compute and account for actual time. Include a conditional later-pilot recommendation at 24 hours.

## 20 December · Second day

Use the [24-hour review](interim_24h.md) as the next decision point. Complete the paired [fresh-site replication](scaling/prospective.md), E21b, D0-E5, [E24](scaling/restarts.md) and [E23](scaling/joint.md). Validate recovery at realistic width under the same medium budget. Keep external data quarantined. Extend data or search only if expected information per unit time justifies the cost. Report automation-conditional successes and raw verified results separately. Preserve the original cycle end, common lock and protections on reserved evaluations.

## 20 December · Proof-artifact test

The [E29 inventory](datasets/kernel_text.md) adds 44.35M positions of alternative renderings of the E16 theorem pool. The [E29b curriculum comparison](scaling/kernel.md) tests fixed pool replacement and expansion to 93.32M positions at identical exposure and common supervision. Charge all E29b fits to the medium-scale budget. Run after E23 main and the E6 batch pilot. Keep external ports separate.

## 20 December · Search after longer pretraining

[E30](scaling/curriculum_search.md) extends the same eight-attempt comparison to the full E23 and E29b grid, including equal padded compute. Budget about .84 exclusive GPU hours within the medium ceiling, plus CPU checks. The larger development panel remains separate.

## 20 December · Verified alternatives and external supply

[E36](training/local_supply.md) mines training-only alternatives under the E33 control. [E37](training/local_policy.md) compares matched supervised, verified and preference updates with E35 lexical controls at fixed call budgets. Preserve the held-back development remainder. [E38](datasets/tau_closure.md) tested offline external dependency builds. Their small incremental yield favors improving direct supervision on the existing screened pool over bulk acquisition from this slice. Next reconcile E30 and D0 depth returns before allocating more GPU time.

## 20 December · Matched cost and second-panel replication

[D0-E7](baselines/budgets.md) reconciled seven prospective draws under token, padded position and time budgets. Continue only the planned subset at 16. Prioritize [E37](training/local_policy.md) with the [linear control](training/pair_control.md), then [E41](scaling/replicate_search.md) if the guard permits. [E39](scaling/premise_groups.md) will estimate whether grouping more names is a cheaper option. Reassess pilot evidence against actual marginal costs.

## 20 December · Using earlier names

[Kernel dependency selection](training/kernel_retrieval.md) supplied an inexpensive ordering for earlier theorems. [Two-step search](scaling/state_retrieval.md) exposed substantial repeated states. [E46](training/context_generation.md) follows E41 with matched human and verified targets across goal-only and augmented input, without new architecture. Recheck transfer to first-action validity, confirmed open states, verified completions and incremental yield before considering further spending.

## 20 December · 28-hour amendment

Finish E41 and E46 on the two existing development panels. Then test whether the same policies gain from live Lean feedback and independent restarts at matched calls, inference work and elapsed time. Compare lexical and symbolic search, context interventions and an explicitly privileged premise diagnostic. Retain independent cold verification and separate CPU costs. In parallel, quantify net new screened positions from source, definitions, states and dependencies, including overlap and usable yields. Revisit self-improvement only with evidence for diverse new trajectories. Prepare a larger pilot on paper. The current student ceiling is 50M.

Report the interim evidence on 21 December in the morning, Zurich time. Reassess at each paired comparison and leave time for the closing audit before 22 December 02:44 UTC.

## 20 December · Evening priorities

* Close [joint scaling](scaling/exposure.md) with both paired seeds. Keep E53's supervised labels, exposure and reported losses intact. Compare [search after symbolic misses](scaling/deferred.md) at fixed probes, actual generation budgets and measured costs.
* Check the [dense boundary and lower action peak](scaling/transfer_rate.md) for optimization loss during transfer. Measure how much [replacing human targets](training/label_control.md) contributes beyond prompt selection. The [pilot of historical generator supply](training/postlude_supply.md) failed its gate. Do not start RL on those examples.
* Keep clean certificates. The [saved-state probe](scaling/branching.md) may screen training slates. Discard its unconfirmed states. Estimate future external data with the [five-subject survey](datasets/strata.md), explicitly separating lexical intake from clean local verification.
* Reassess [pilot readiness](scaling/pilot_assessment.md) against the two current widths, the quality and repetition of the available text, paired proof outcomes and the full cost of both fitting and serving. No student above 50M.

## 20 December · Owner request on Goedel-Prover-V3

In parallel with the existing queue, [E60](datasets/goedel_v3.md) audits the pinned V3 train release and applicability of adaptive imitation to small students. Test whether short independently checkable actions and edits can be extracted, quantify missing provenance, and keep competition and uncertain rows quarantined. Design a matched comparison of continued human supervision, teacher proofs, local state transitions, correction sequences, and student-specific difficulty selection. Keep independent expert iteration as a comparator. Measure fresh sampling on training failures before deciding on further self-improvement. Report acquisition, replay and student optimization separately. Include these findings in the 21 December morning assessment. No change to the 28-hour medium cap, 50M ceiling, cycle deadline or evaluation boundaries.
