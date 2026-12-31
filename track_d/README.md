# Track D runbook

**Closed 20 December 2026 at 23:45 UTC.** [Final report](../reports/track_d/FINAL.md). The owner-directed closeout is complete. Prior operating permissions and queue instructions below are historical. Do not resume work without renewed owner authorization. Keep all protected evaluations closed.


**Current owner authorization, 20 December 2026 at 16:15 UTC.** D0/D1 only on Ribeiro through 22 December 02:44 UTC. The cumulative medium budget is 28 exclusive GPU-hours including prior charges. Student training is capped at 50M parameters. Preserve the common lock, workload checks, all safety controls and evaluation boundaries. Full available CPU and RAM are authorized. Historical lower limits below are superseded. See [Section 0](../reports/track_d/README.md).

Use the independent clone in /tmp/lvr-spongn/track-d/repo only during the [authorized cycle](../reports/track_d/README.md). Run from its root. Private environment created with Python 3.12.3 via `python3 -m venv --without-pip ../env`. Its site-packages/readonly.pth points at the host venv_vllm Python 3.12 site-packages for read-only use. Set PYTHONDONTWRITEBYTECODE=1. Torch 2.14.0, Transformers 5.25.1, NumPy 2.3.5. All caches and results stay outside Git. CPU scripts use affinity and bounded threads. Host EPYC 7763, 64 cores, 503 GiB RAM, L40S 46068 MiB. Lean and data revisions are in the data register.

```bash
python3 track_d/fetch.py
bash track_d/cpu.sh unittest track_d.test_reference
bash track_d/cpu.sh track_d.kimina Distill
bash track_d/cpu.sh track_d.kimina RL
THREADS=1 CORES=8 bash track_d/cpu.sh track_d.verify
bash track_d/cpu.sh track_d.train --name graph-17 --pause-at 300
for seed in 17 29 43; do bash track_d/cpu.sh track_d.train --name graph-$seed --seed $seed; done
bash track_d/cpu.sh track_d.train --name graph-repeat --seed 17
THREADS=1 bash track_d/cpu.sh track_d.data
bash track_d/pair.sh
```

Use a fresh output root on an isolated reproduction machine. Existing results may resume or refuse overwrite. CPU candidates and trace data are private. The graph fixtures deliberately ignore only the unused-variables linter. For mixed GPU inference, review READY and the live protocol, verify status, run the throwaway test and use only `bash track_d/queue.sh` on the host. Never run the CUDA entry point directly. Keep total resource use below the shared limits. Inspect `tmux -L lvr-track-d list-sessions` and workspace logs before any launch. Place STOP or PAUSE in the private root or clone to interrupt. Never clear owner controls.

For Mathlib controls run `THREADS=1 CORES=9-11 bash track_d/cpu.sh track_d.dev controls`. Launch `timeout 9h bash track_d/follow.sh` once alongside the queue and training pair. It checks D0 symbolic controls, waits for complete student checkpoints before CPU evaluation and then checks D0 mixed candidates. For independent reruns of a single stage use `bash track_d/cpu.sh track_d.dev formal-192-17` or `bash track_d/cpu.sh track_d.score Distill`. Reconcile the student panel with `python3 -m track_d.metrics formal-192-17` and repeat for formal-64-17. Timing summaries for resumed evaluation jobs cover only the current process, while per-proof times include earlier records. Retain the external process logs.

`bash track_d/action.sh` repeats the paired runs with per-example loss normalization. `THREADS=3 bash track_d/cpu.sh track_d.rank formal-192-17` scores a fixed control slate from the completed checkpoint. Substitute the 64-byte run name for the other arm. `THREADS=4 CORES=3-8 bash track_d/cpu.sh track_d.yield_screen` freezes 1,024 training examples, checkpoints predictions in groups of 32 and verifier results by root. Resume with the same command and unchanged source revision and checkpoint.

After the train yield screen run `THREADS=1 bash track_d/cpu.sh track_d.reconcile` for the initially uncertified slots, then `bash track_d/continue.sh` for the matched H/M/S continuations if the verified root count is sufficient. All arms start from the final 192-byte checkpoint, reset the optimizer, and share draws and sampling seeds. The script rechecks each candidate in Lean first. A pre-execution test caught unequal replacement label draws in 823e969, fixed in aee8b31 before use.

`THREADS=6 CORES=16-23 bash track_d/cpu.sh track_d.incremental` runs D1-E4 after E3. It resumes per-slot records. Keep the same code, inputs and checkpoint hashes. The raw logs remain private. E3 ledger training times are in-loop measurements. CPU seconds include evaluation setup where recorded.

D1-E5. Run `bash track_d/scale.sh 3` and `bash track_d/scale.sh 10` on the assigned disjoint CPU sets. Once E4 is complete launch `timeout 16h bash track_d/measure.sh`. This checks the common support, waits for complete checkpoints, selects by separate calibration NLL, reranks the eight human actions and measures greedy residual actions. CUDA remains disabled. The greedy per-arm generation time is recorded separately in scale-panel/scale-*-greedy.json. The two scripts ending in scale_eval.py and scale_generate.py can each be run directly via the CPU wrapper. Never substitute a different training corpus for a resumed run.

D0 mixed panel. Use `THREADS=1 bash track_d/cpu.sh track_d.preflight` for version compatibility. The initial grammar in score.py was too restrictive. Use `THREADS=1 CORES=12-14 bash track_d/cpu.sh track_d.replay_mixed Distill mixed` and repeat for RL. `bash track_d/cpu.sh track_d.budget_report mixed` reports the revised figures. Subject to the shared queue, use `bash track_d/budget.sh extra` and separately `bash track_d/budget.sh long` on the host. Run the budget reporter with arguments `mixed extra` for eight short draws and `long` for four longer draws. Use a single wrapper per workload and always leave other agents a turn.

D1-E6 uses `bash track_d/queue.sh fit` on the verified host under the common protocol. The four runs checkpoint every 250 updates and the first restarts at 250. After all four and the E5 support checks, run `THREADS=5 CORES=16-21 bash track_d/cpu.sh track_d.context_eval` separately on CPU. Do not overlap on those cores with E5 measurement. `bash track_d/cpu.sh track_d.visibility` gives the training-only identifier coverage diagnostic.

For the post hoc sensitivity run use `THREADS=1 bash track_d/cpu.sh track_d.sensitivity` after scoring both E2 conditions. It reads only “unsupported” records, retains the frozen files and logs new checks in sensitivity.json.

D1-E7 commands. `THREADS=1 bash track_d/cpu.sh track_d.chars` prepares the training alphabet. Use `bash track_d/queue.sh T` for tactic imitation and a separate turn via `bash track_d/queue.sh J` for the auxiliary LM loss under the same GPU protocol. `THREADS=5 CORES=22-27 bash track_d/cpu.sh track_d.char_eval` reuses the frozen E5 support after both training arms have completed. Wait for the context evaluation to finish before reusing these cores.

D0-E3. Launch `timeout 12h bash track_d/valid_check.sh` then the separate GPU tickets `bash track_d/queue.sh valid-Distill` and later `bash track_d/queue.sh valid-RL`. Interrupted batches with .partial suffix do not count and need a fresh ticket. Unchanged full batches resume by filename.

E8a. `THREADS=1 CORES=1-5 bash track_d/cpu.sh unittest track_d.test_cleanup track_d.test_reference`. After E5 support has finished, use `THREADS=1 CORES=1-5 bash track_d/cpu.sh track_d.cleanup skip simp ext lexical human` and after E7 decoding use the same command with arms `T J`. Never feed the human development diagnostic back into training.

After D0-E3 replay, `THREADS=1 CORES=11 bash track_d/cpu.sh track_d.valid_report` emits aggregates. Use argument `Distill` for the checkpoint-specific interim result. The output excludes scripts, prompts and statement identifiers.

Data v2. Run `THREADS=1 CORES=11 bash track_d/cpu.sh unittest track_d.test_expanded` and `THREADS=1 CORES=11 bash track_d/cpu.sh track_d.expanded` after v1. The selector verifies the pinned site counter. Never open additional sources beyond the computed bound.

E5 resource audit via `THREADS=1 CORES=11 bash track_d/cpu.sh track_d.memory_check`. For E9, use the same CPU wrapper for `unittest track_d.test_cache` and `track_d.diversity` to measure both training schedules. Launch separate locked GPU jobs via `bash track_d/queue.sh wide-T` and `bash track_d/queue.sh wide-J`. These names denote the larger data pool. Parameter counts match E7.

Use `timeout 14h bash track_d/study.sh` after starting the E8a controls in a separate process. This covers T and J for E8a and sequential E9 slates, sharing exact checks within E9. Run **one** writer to diversity/checks. For a fresh v2 calibration after wide-T and wide-J use `THREADS=4 CORES=22-27 bash track_d/cpu.sh track_d.wide_calibrate` after char_eval exits. Then launch `bash track_d/queue.sh decode` on its own GPU turn. Do not include the human arm in a learned score.

For E10 and the direct positive audit run `THREADS=1 CORES=16-21 bash track_d/cpu.sh track_d.names` after E5 and E7 evaluation. The direct control uses E7's 24 GiB address-space limit. Keep the E8 and E9 postlude measurements separate.

E11. Obtain public metadata with `curl -fsSL 'https://huggingface.co/api/models/ByteDance-Seed/BFS-Prover-V2-7B/revision/533d59fc6b5e04ae6e2c25f1d88cf921061169d0?blobs=true' -o ../bfs-card.json`. Use the CPU wrapper for `track_d.bfs_audit`, then `THREADS=1 CORES=6-9 bash track_d/cpu.sh track_d.supply H F`. After RL releases its ticket, `bash track_d/series.sh` runs the E9 fits, calibration, E9 rollout, E11 generation and E11 replay serially. Each GPU step takes a new ticket. Check study.sh is still active or resume for E9 verification. For an independent E11 run use `bash track_d/queue.sh supply`, then `THREADS=1 CORES=22-25 bash track_d/cpu.sh track_d.supply S B`. Require the local teacher and all frozen input hashes to match. No training in the supply screen.

For the separate E3 parser review run `THREADS=1 CORES=12-14 bash track_d/cpu.sh track_d.valid_sensitivity` only after the frozen records are complete for both checkpoints. For E12, `THREADS=5 CORES=16-21 bash track_d/cpu.sh track_d.replicate names char-T-10 char-J-10` starts the separate CPU panel.

E12 replicate with `bash track_d/queue.sh repeat` on its own turn, then `THREADS=5 CORES=16-21 bash track_d/cpu.sh track_d.replicate seed29-T-10 seed29-J-10`. Run the CPU module `track_d.replication_report char-T-10 char-J-10 seed29-T-10 seed29-J-10`. E13 inventory via `THREADS=1 CORES=6-11 bash track_d/cpu.sh track_d.terminal` after data v2 and E2.

After E13a run `THREADS=1 CORES=15 bash track_d/cpu.sh track_d.terminal_fit` (no argument, CPU schedule preflight only) and `THREADS=5 CORES=6-11 bash track_d/cpu.sh track_d.direct names char-T-10`. After the first E12 evaluation is finished, `timeout 12h bash track_d/confirm.sh` waits for series.sh to release the GPU, then takes separate turns for the second paired E12 fit and the six E13b continuations. It evaluates both sets of checkpoints sequentially on CPU. Do not run duplicate tickets. Resume a completed fit by calling the CPU evaluator directly. Training and monitoring must respect the authorization deadline and all shared controls.

D0-E4. `THREADS=1 CORES=15 bash track_d/cpu.sh track_d.cutoffs` audits the E3 truncated prompts. After the audit, `bash track_d/cutoff_series.sh` waits for E13 to release the GPU and takes one FIFO turn per arm, ending with a CPU cross-check. Do not overlap tickets or extend a stopped run. On an isolated reproduction without E13, run `bash track_d/queue.sh cutoff-Distill-restart`, then cutoff-Distill-continue, cutoff-RL-continue and cutoff-RL-restart separately. Finally run `THREADS=1 CORES=15 bash track_d/cpu.sh track_d.cutoff_report`.

E14. `THREADS=1 CORES=15 bash track_d/cpu.sh track_d.capacity` generates the draw audit. Build the private diagnostic module with `bash track_d/build_probe.sh` and smoke test via `THREADS=1 CORES=15 bash track_d/cpu.sh track_d.progress`. After completing the wide-T reference ticket, use `bash track_d/capacity_series.sh` on the host. In the live cycle a private priority-capacity marker requests that this script run before wide-J instead. Do not run both. Each new stage uses a separate shared turn. The guard bills the prior reference ticket and all E14 turns including failed attempts. CPU calibration chooses rates without access to the held-out panel.

E14 controls. After building TrackDProbe, run `THREADS=1 CORES=12-15,26-27 bash track_d/cpu.sh track_d.capacity_panel`. The seven invalid headers remain flagged and count against every approach. Diagnostic Lean parsing and tactic application are separate from standalone and follow-up cold verifications.

E14 metrics. `timeout 18h bash track_d/capacity_watch.sh` waits for complete fits and control checks, then runs primary, paired and any extended readouts, sequentially on the same six CPU cores. For a completed phase use the saved records. For interrupted verification re-run the watcher with exactly the same source and training hashes. The historical unbalanced-header survey is `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.header_audit`.

Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.capacity_report primary paired more` after all E14 phases. Omit unfinished phases (or all for control counts). Counts use actual verified results only. Shared CPU checks are charged once in the ledger and separately as if standalone for each model's marginal cost.

E14b. `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.capacity v1-preflight` prepares the smaller-pool draw audit. After the main comparisons and E12, run `bash track_d/corpus_series.sh`. Live scheduling calls this before the first cutoff ticket when priority-capacity is present. The budget includes the E7-T and E12 repeat tickets as well as wide-T and every E14 ticket. Use the CPU module `track_d.capacity_metrics v1`, then v1-paired if second-seed training completed, on the same six-core assignment as the main readout after it finishes. Include these phase names when calling capacity_report.

E14 post hoc audit. Run the CPU modules `track_d.transition test`, `track_d.transition controls primary paired more v1 v1-paired` and `track_d.finisher` after the corresponding measurements. Each uses at most four Lean workers. Report with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.progress_report primary paired more v1 v1-paired`. Omit unmeasured phases. Keep the original capacity_report output alongside it. No new GPU training.

E14c. After the skip check and first open-state audit complete, use `THREADS=4 CORES=16-19 bash track_d/cpu.sh track_d.second_step controls primary paired`. Following the doubled fits, append the more arm with `track_d.second_step more`. Aggregate via `track_d.second_step report primary paired more`. Use only one writer. During the live cycle `timeout 16h bash track_d/capacity_follow.sh` handles the initial second steps, the more audit, its second steps and the E14b readouts sequentially. Set the initial steps to four free cores and use the six capacity_watch cores after its last phase. It assumes both v1 seeds fit the allowance. If only one fits, the final wait may expire with no second-seed readout.

For E11, after all four completed replays use `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.supply_report`. This recomputes the train manifest and checks the original E2 controls before counting yield.

For the E14 rate sensitivity run CPU modules `track_d.capacity_metrics alternate`, `track_d.transition alternate`, `track_d.capacity_report alternate` and `track_d.progress_report alternate`. Never combine alternate with the original report phases.

E15 after E13a. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.novel preflight`, then `THREADS=1 CORES=22-25 bash track_d/cpu.sh track_d.novel H F`. In the current cycle `timeout 6h bash track_d/novel_controls.sh` waits for E11 checking, audits E11 supply and uses the same CPU group for H and F. No rollout or student training in this step. Use one writer to the E15 check cache.

E15 inference after E11 and E12. Check the CPU modules `track_d.novel_generate screen S17`, `screen S29` and `screen B` for eligibility, with exit 3 indicating a failed supply floor. Use only the eligible locked turns `bash track_d/queue.sh novel-S17`, `novel-S29` and `novel-B`, then use CPU module `track_d.novel S17 S29 B` with the eligible names and four cores after F. The live automation `timeout 18h bash track_d/novel_series.sh` handles these after D0-E4 and E11 measurements finish. No additional GPU requests should overlap this chain.

For the paired rate sensitivity, run `bash track_d/queue.sh capacity-alternate-pair` after verifying 1,800 guarded seconds remain. In the live cycle queue.sh does this once before the Distill continuation. Never duplicate. The paired readout uses `timeout 12h bash track_d/alternate_watch.sh` after the v1-paired audit. Append alternate-pair when reporting alternate, keeping both separate from the main comparisons.

Run the read-only CPU modules `track_d.paired_reports slate` for E9 and `track_d.paired_reports direct` for E13 once all slots and replays are complete. No model loading or training.

E14d after E9. Use `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.sampling preflight`. After the paired rate study and with at least 1,000 guarded seconds remaining, run `bash track_d/queue.sh capacity-draws`. The live queue does this once before the RL continuation. Use `timeout 14h bash track_d/sampling_watch.sh` after E9's last slate check exits to run the name8 and verify stages on the same four CPU cores. The sampling monitor never initializes CUDA. Do not run duplicate check writers.

Aggregate via the CPU wrapper with `track_d.sampling_report controls` once name8 finishes, and `track_d.sampling_report` once all E14d draws finish. Use a single reporting thread. Counts are first-k coverage for the actual ordered slates including the greedy slot.

E16 survey. In the private root check out proto-lean-corpus 427d89d2de790fbad7bdb7290aea5d2d3b920498 in proto, and use its frozen lock with `UV_PROJECT_ENVIRONMENT=/tmp/lvr-spongn/track-d/corpus-env uv sync --frozen --no-dev --no-install-project --python /usr/bin/python3` from that directory and a private UV_CACHE_DIR. From the Track D repo use `THREADS=1 CORES=6 bash track_d/cpu.sh track_d.acquire_external` with access to public Hugging Face. Then `CORES=6-8 bash track_d/corpus.sh track_d.external`. Test native isolation only on the synthetic fixture with `bash track_d/corpus.sh track_d.proto_smoke`. The independent restricted check is `CORES=6-9 bash track_d/corpus.sh track_d.scalar`. No external raw scripts or headers may be run as standalone programs. Keep all survey artifacts outside training.

For the separate trusted v2 corpus use `THREADS=1 CORES=9 bash track_d/cpu.sh track_d.proof_terms smoke` followed by `THREADS=1 CORES=16-19 bash track_d/cpu.sh track_d.proof_terms all`. Use only the pinned v2 manifest and its existing compiled Mathlib installation.

### D1-E16 and E17

The separate proto environment uses the frozen lockfile at the revision checked in `corpus.sh`. Use the paths in [the survey](../reports/track_d/datasets/external.md). No archive credentials are needed for the pinned upstream sample. Only the narrow scalar adapter runs Lean on reconstructed inputs.

```bash
bash track_d/corpus.sh track_d.external
bash track_d/corpus.sh track_d.external fences
bash track_d/corpus.sh track_d.scalar
THREADS=1 CORES=6-9 bash track_d/cpu.sh track_d.proof_terms all
THREADS=1 CORES=6 bash track_d/cpu.sh track_d.richer
THREADS=2 CORES=16-18 bash track_d/cpu.sh track_d.recipe_data
THREADS=1 CORES=10 bash track_d/cpu.sh unittest track_d.test_recipe
THREADS=4 CORES=6-9 bash track_d/cpu.sh track_d.context_audit
THREADS=4 CORES=6-9 bash track_d/cpu.sh track_d.context_audit wide-T-10 capacity-large-17-10 capacity-reference-29-10 capacity-large-29-10
```

Run the data preparation once in a clean artifact root. Preserve existing schedules and fitted weights when resuming. On Ribeiro launch `bash track_d/recipe_series.sh` once. It waits for E15 generation to return before submitting one ticket per size. Both use the cumulative E14 budget, measured from usage records and guarded during the active ticket. The CPU companion `bash track_d/recipe_watch.sh` validates marker files, then measures final and pre-reset checkpoints. Resume interrupted verification with the same manifest and tag. Use `track_d.panel_overlap` to reproduce development support overlap with science.

Use `CORES=10 bash track_d/corpus.sh track_d.external_sizes` after the alternate fence survey. The separate `THREADS=1 CORES=11 bash track_d/cpu.sh track_d.tau_sample` requires public network access only for missing pinned files and metadata. It carries out a text survey without importing any Lean modules.

For the E14 exposure audit use `THREADS=4 CORES=6-9 bash track_d/cpu.sh track_d.exposure_audit`. This reconstructs sampled row identities from the same seed, checks the original draw manifests, and scores only frozen fits. To reproduce the E15 audit, use `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.novel_report controls` and then omit controls after all three rollouts and replays. Use `track_d.recipe_report` and `track_d.recipe_report early` after the E17 CPU watcher finishes. See [isolated checker](../reports/track_d/datasets/checker.md) for Docker prerequisites.

For D0-E5 call `track_d.cutoffs.preflight()` under the CPU environment, then `bash track_d/four_series.sh`. This waits for both E17 training tickets to close. Each new Valid slot is a separate shared turn with three single-threaded Lean checks during generation. The original E4 cohort readout was byte-identical after extending its runner. Use `THREADS=1 CORES=19 bash track_d/cpu.sh track_d.four_report 4` on the complete set. A prefix report can use argument 1, 2 or 3 after both checkpoints reach it.

Rebuild E17 loss and clipping figures and tabular probes from the six summaries with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.recipe_curves`. Reproduce the initial scale probe with `THREADS=4 CORES=6-9 bash track_d/cpu.sh track_d.initialization` on the unchanged E17 schedule.

## E19 single-size controls

Use the frozen E17 bundle and pilot results. Run once in the isolated workspace.

```bash
THREADS=1 CORES=10 bash track_d/cpu.sh unittest track_d.test_density track_d.test_recipe
THREADS=3 CORES=6-9 bash track_d/cpu.sh track_d.density_data
THREADS=2 CORES=6-8 bash track_d/cpu.sh track_d.density_audit
```

Launch `bash track_d/density_series.sh` once in the Track D tmux namespace. It waits for the last D0-E5 report and submits serial, isolated GPU tickets. The companion `bash track_d/density_watch.sh` waits for E17 CPU completion and the matching training receipt before evaluating. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.density_report 17` or use 29 to rebuild each result from cached verification. Preserve the data files for resume.

The 21:12 UTC amendment gives E19 priority after Distill draw 2 when `priority-density` exists under the Track D artifact root. Its normal post-E5 waiter skips completed seeds. The current 28-hour cap includes the original tickets, E19 and all new tickets prefixed `d1-medium-`. Check remaining guarded seconds with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.capacity remaining`. Use one serial queue only.

## E20 tuned paired replication

Run `THREADS=1 CORES=10 bash track_d/cpu.sh unittest track_d.test_pretrain track_d.test_capacity track_d.test_recipe track_d.test_density` and `THREADS=3 CORES=6-9 bash track_d/cpu.sh track_d.pretrain prepare`. Preserve E17 and E19 schedules and results. Use the single D0 serial chain with `priority-pretrain` in the artifact root to insert tuning before RL draw 3 and confirmation before Distill draw 3. The stages are `bash track_d/pretrain_series.sh tune` then `bash track_d/pretrain_series.sh confirm`. Never launch a second queue while a ticket or another generation chain is outstanding. The companion `bash track_d/pretrain_watch.sh` replays only new selected and reference outcomes on CPU. After both E19 and E20 evaluations, run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.pretrain_report` for aggregate metrics and paired intervals.

For the two hash-locked E22 leaf files, run `bash track_d/port_pilot.sh tau` after the pinned Tau sample and E18 isolated checker setup. Original source stays inside the local cache. The checker appends diagnostics only inside the temporary input. No training use.

For E21 run `THREADS=1 CORES=10 bash track_d/cpu.sh unittest track_d.test_width track_d.test_cache` followed by `THREADS=4 CORES=6-9 bash track_d/cpu.sh track_d.coordinates`. Keep the E17 data file and CPU probe inputs fixed. Width-aware parameterization is opt-in.

For E21b, run `THREADS=1 CORES=11 bash track_d/cpu.sh unittest track_d.test_width track_d.test_cache track_d.test_recipe track_d.test_pretrain track_d.test_density track_d.test_capacity`. Use `priority-transfer` in the artifact root to insert `bash track_d/transfer_series.sh` before Distill draw 4 after E20 confirmations, with the same one-ticket policy. After all E20 control replays and E21b fits, run `THREADS=5 CORES=6-11 bash track_d/cpu.sh track_d.transfer_eval`. For E17, pipe the saved JSON from `track_d.recipe_report` through `track_d.recipe_table` and run `track_d.self_audit controls recipe-pilot recipe-large` to count the token-aware sensitivity exclusion.

E23 initial exposure audit uses `THREADS=3 CORES=6-9 bash track_d/cpu.sh track_d.joint_data` followed by `THREADS=2 CORES=6-8 bash track_d/cpu.sh track_d.joint_audit`. These manifests measure training overlap. See the [design correction](../reports/track_d/scaling/joint.md) before any fitting.

Run `THREADS=1 CORES=10 bash track_d/cpu.sh unittest track_d.test_joint`, then `THREADS=3 CORES=6-9 bash track_d/cpu.sh track_d.disjoint` followed by `THREADS=2 CORES=6-8 bash track_d/cpu.sh track_d.disjoint_audit`. Only the revised E23 pools under the disjoint artifact directory are candidates for fitting. Do not use the initial overlap audit bundles.

Run `THREADS=1 CORES=12-13 bash track_d/cpu.sh track_d.strip_audit` after all E14 and E17 replays to independently test removal of declaration-name arguments. The altered tactics never enter the measured policy outputs.

For the E14d strict audit store the complete output of `track_d.sampling_report` as `sampling-full.json` in the local artifact root, then run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.sampling_strict`. It rechecks original winning slots under the extra name restriction.

For the E15 conditional attribution check, use `THREADS=1 CORES=22-25 bash track_d/cpu.sh track_d.novel_fixed` after reconciliation of the three generators. It only tests the 41 sites beyond human and first-name controls.

For E23, only after the E5 and prior medium tickets have released and the run decision is documented, use `bash track_d/joint_series.sh main` with the CPU companion `bash track_d/joint_watch.sh main`. The conditional extension uses argument `long` on each after the main series. After both seeds finish and E20 is verified, run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.joint_eval report` for the main matrix or use `extended` for the matched-6ND analysis. Stage and optimizer controls are checked by `THREADS=1 CORES=10 bash track_d/cpu.sh unittest track_d.test_joint track_d.test_width track_d.test_cache track_d.test_recipe track_d.test_pretrain track_d.test_density track_d.test_capacity`.

For the authorized E14 private handoff only, `THREADS=2 CORES=16-17 bash track_d/cpu.sh track_d.science_export` checks the eight original checkpoint digests and the alphabet, exports only inference state and validates exact FP32 equality. This step is local. The [Swart handoff](../reports/handoff/engineering_to_science/2026-12-20_swart.md) records actual transfer status.

E24 requires the original E14 and E14c manifests. Run `THREADS=1 CORES=16-20 bash track_d/cpu.sh track_d.restarts names` once, then `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.restart_report` for controls. Run `bash track_d/next_series.sh` as the sole continuation of the existing E5 series. It waits for the final D0 report, executes one E24 generation ticket per confirmation seed, then invokes the main E23 series. Do not start an additional GPU series. CPU companions are `bash track_d/restart_watch.sh` and `bash track_d/joint_watch.sh main` on separate cores. Use `bash track_d/transfer_watch.sh` to summarize E20 after the final audit, then evaluate E21b. E24 uses disjoint replay cores and waits for generation receipts. Preserve caches and logs to resume.

For the E25 CPU-only replay on this Ribeiro topology, use the following in a fresh artifact root containing the E14 and E17 inputs. The installer checks the measurements and refuses to overwrite a profile.

```bash
THREADS=1 CORES=0-15,21-29,34-63 bash track_d/cpu.sh track_d.lean_throughput 6 12 24 40 54
THREADS=1 CORES=0-15,21-29,34-63,64-79,85-93,98-127 bash track_d/cpu.sh track_d.lean_throughput 72-smt 90-smt 54-repeat 40-repeat
THREADS=1 CORES=6-11 bash track_d/cpu.sh track_d.lean_profile
LVR_D_CPU_POOL=1 THREADS=1 CORES=6-11 bash track_d/cpu.sh track_d.lean_throughput 54-pool
THREADS=1 CORES=10-11 bash track_d/cpu.sh unittest track_d/test_*.py
```

The shared limit affects only the opt-in CPU verifiers. Leave the profile immutable while any verifier is running. Reassess on any change in workload or host topology.

Reproduce [E26](../reports/track_d/datasets/tau_order.md) in a fresh output directory with the E22 pinned Git tree, libraries and private Docker adapter present. Use the full sequence only on the reviewed manifest. The two preliminary container timings must agree on every outcome and the six-worker trial must be faster before proceeding.

```bash
THREADS=1 CORES=12 bash track_d/cpu.sh track_d.tau_order
THREADS=1 CORES=12 bash track_d/cpu.sh track_d.tau_screen
for phase in pair six rest confirm; do bash track_d/port_pilot.sh order "$phase" || break; done
THREADS=1 CORES=12 bash track_d/cpu.sh track_d.tau_yield
```

E25b replays the entire original E24 identifier control after its receipt exists. Run `LVR_D_CPU_POOL=1 THREADS=1 CORES=16-20 bash track_d/cpu.sh track_d.lean_recheck`. Reuse the measured profile only on the recorded host.

E27 uses additional dev sites. Run `THREADS=1 CORES=12 bash track_d/cpu.sh track_d.prospective freeze`, then `THREADS=5 CORES=6-11 bash track_d/cpu.sh track_d.prospective controls`. The companion `bash track_d/prospective_watch.sh` waits for the completed E20 and E23 evaluation receipts. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.prospective_report selected joint` for the combined readout after both stages.

For the E27 decoder check use `THREADS=5 CORES=0-5 bash track_d/cpu.sh track_d.cpu_decode test` after the seed 29 E20 evaluation. Verify earlier CPU records against concurrent inference on four checkpoints.

After the completed E20 readout run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.pretrain_table` for the TSV. Each phase has a first and last probe. The phase mean and endpoint metrics repeat on both lines.

For E28 use `THREADS=1 CORES=12 bash track_d/cpu.sh unittest track_d.test_recovery track_d.test_recipe`. On this cycle the optional local priority-recovery marker enables three separate queue turns immediately before the last E5 RL turn. For an independent rehearsal with new artifact directories, invoke `bash track_d/queue.sh recovery-1`, then recovery-2 and recovery-3 with the same command. Finish with `THREADS=2 CORES=12-13 bash track_d/cpu.sh track_d.recovery report`. Do not resubmit completed tickets.

For E28b use the separate priority-recoverydet marker before restart-29, or the independent queue sequence with prefix recoverydet instead of recovery. Run the comparison with `TRACK_D_DETERMINISTIC=1 THREADS=2 CORES=12-13 bash track_d/cpu.sh track_d.recovery report`.

For D0-E6 first reproduce the earlier E5 three-slot summary and run `THREADS=1 CORES=12 bash track_d/cpu.sh unittest track_d.test_depth`. Use `bash track_d/depth_series.sh pilot` for one additional Kimina draw per checkpoint after E23 main training. Arguments eight, sixteen and thirtytwo require the preceding report and a documented decision. Inspect `track_d.depth_report` for the prospective-only and symbolic-first cost definitions. These are development data only.

For [E29](../reports/track_d/datasets/kernel_text.md), run `THREADS=1 CORES=34-39 bash track_d/cpu.sh track_d.kernel_text smoke` then sample and all. For the next four modules use `THREADS=2 CORES=34-36 bash track_d/cpu.sh` followed by `track_d.kernel_pool`, `track_d.kernel_overlap`, `track_d.kernel_plan` and `track_d.kernel_audit` in order. All steps require the local E16 and E23 artifacts. The manifest-bound tensor hashes refer to this environment. Review regenerations before use. The independent build check reconstructs the entire kernel input/label array and all distinct counts and inspects the original state stream. Run `bash track_d/kernel_series.sh fit` as the sole continuation after E6 draw five and `bash track_d/kernel_series.sh eval` as its independent CPU companion. Check `track_d.test_kernel`, `track_d.test_joint` and `track_d.test_recipe` before training.

After both E24 reports run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.restart_table` to obtain the portable per-policy, per-comparator table. The underlying reports include generation, call budgets, repeated checks and early-stop sensitivities.

For E23 extended training, run `bash track_d/after_kernel.sh` with `bash track_d/joint_watch.sh long` in separate Track D sessions. Fitting waits for the last E29b training receipt. The watcher produces joint-extended.json after Lean. Render the table with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.curriculum_table joint-extended`. The other supported inputs are joint-main and kernel-summary.
