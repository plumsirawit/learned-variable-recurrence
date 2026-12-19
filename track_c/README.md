# Euler Track C

Run from the repository root. See the [status](../reports/track_c/STATUS.md), [hypotheses](../reports/track_c/hypotheses/) and [environment](../reports/track_c/OPERATIONS.md). Nothing in this directory trains or modifies the production prover. Run Slurm jobs from a clean checkout of the recorded revision and leave their code unchanged until completion. The ignored directory holds job logs and local artifacts.

## Diagnostics and Lean

Python 3.10.12 standard library and installed Lean 4.35.0 release eb6cafb7. C00 is a diagnostic for the original search implementation. It reads the original revision so the negative control survives the upstream fixes.

```sh
mkdir -p track_c/runs
python3 track_c/audit_search.py
python3 track_c/test_analyze.py
python3 track_c/schedule.py
sbatch --time=00:05:00 track_c/collect.sh smoke
# After the smoke result, submit one full collection and two downstream jobs.
id=$(sbatch --parsable track_c/collect.sh full)
sbatch --dependency=afterok:$id --kill-on-invalid-dep=yes track_c/analyze.sh track_c/runs/$id.raw
sbatch --dependency=afterok:$id --kill-on-invalid-dep=yes track_c/schedule.sh track_c/runs/$id.raw
```

The collector uses the elan release path directly. Lean command output can be buffered until elaboration ends. Each successful collection ends in DONE with the exact row count. Partial logs are never input. Each policy analysis writes track_c/runs/JOBID.json. C01 arms are K (keep), R (return to root), J (joint) and N (no probe). The suffix is the follow-up budget, with one extra root action for N up to menu exhaustion. J at 7 is still a seven-action budget. X uses the original features and F adds observed effect. U uses unrelated feedback. cov uses marginal coverage. Times are replayed action times, with index overhead reported separately.

## Two-ended rewriting

```sh
uv venv --offline --no-cache --python /usr/bin/python3 track_c/runs/venv
uv pip install --no-cache --python track_c/runs/venv/bin/python --only-binary :all: numpy==2.2.6
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python -m track_c.test_ends
sbatch --cpus-per-task=1 --time=00:08:00 track_c/ends.sh smoke
# After smoke
sbatch track_c/ends.sh full
```

C03 writes disjoint JSON files for every seed, data count and width into track_c/runs/JOBID/. Each contains one solved bit and actual calls and rows per input per arm. The Slurm script aggregates after all workers succeed. Regenerate with `track_c/runs/venv/bin/python -m track_c.summarize track_c/runs/JOBID`. For a restart copy only complete seed-size-width JSONs into a fresh directory, then run the same three `-m track_c.ends DIR SEED full` commands inside a Slurm allocation on the identical revision. Existing cells are skipped after evaluation hash verification. Train data and weights are deterministic regenerations, subject to BLAS variation across hosts.

STOP or PAUSE in the repo root interrupts at safe checks. For emergency cancellation use scancel with the specific Track C job number. Do not cancel unrelated account jobs. Never stage raw files, mail addresses from the environment, or model artifacts.

Optionally export TRACK_C_RECIPIENT to the authorized owner address before full submission for an aggregate host-mail report. No recipient is stored in Git. If the job reports mail failure, check for an already delivered report and use the authorized Gmail fallback.

## Failed-attempt telemetry

C04 needs the same NumPy environment as C03. Use the original collection job ID for id and submit `sbatch --dependency=afterok:$id --kill-on-invalid-dep=yes track_c/route.sh track_c/runs/$id.raw`. The script runs a synthetic test first. The output arrays survivors and exclusive are ordered fit, calibration, held out. The primary arrays compare F with a named arm using point estimate, lower and upper interval in percent of total raw heartbeats saved. Arm names ending in prob use probability alone.

C01S runs on the same release with `sbatch track_c/source.sh track_c/runs/$id.raw`. It writes attrition counts in the job log, a new raw file and two summaries for the subset.

## Certified retry study

Use the C03 NumPy environment plus the same Lean release as C01. Run `OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python -m track_c.test_retry`, then `sbatch --time=00:10:00 track_c/retry.sh smoke` and after the smoke check `sbatch track_c/retry.sh full`. Pass the same optional mail environment variable as for C03. Successful batches of 25 pairs are checkpointed after Lean checks the proof terms. The current Lean file is reused. The witness hashes and deterministic regeneration provide an audit trail. Resume only with the identical code and interpreter, by copying completed per-batch JSONs to a fresh job directory before running `-m track_c.retry DIR full` with the script's environment inside Slurm. Completed batches are matched by ordered pair hash.

**Corrected full collection (C01R)**. The single-worker collector now includes the checker fix too. For the audited rerun use `id=$(sbatch --parsable track_c/parallel.sh)` instead of collect.sh full. Optionally supply the initial raw path to parallel.sh to assert equal row identities. Follow the same four downstream analysis commands, each with an afterok dependency on that ID. Original uncorrected collection commit 12c3b6c is retained for historical diagnostics only.

## Library endpoint search

Use the matched C01S raw file for metadata. Only declaration names, modules, type keys and original feature names enter the slate. Verify the smoke log before full submission.

```sh
sbatch --time=00:10:00 track_c/equations.sh smoke track_c/runs/$source_id.raw
sbatch track_c/equations.sh full track_c/runs/$source_id.raw
```

The runner builds its Lean source under the ignored job folder. It prepends the kernel-validation functions from Collect.lean to Equations.lean.in. Keep both files at the same recorded revision. Inspect the generated summary and the job log. File results.jsonl contains every attempted rewrite cost and closure depth, without proof bodies. Regenerate the summary with `python3 track_c/equations.py track_c/runs/JOBID`.

## C07 · failed-path checkpoint selection

Use the same pinned NumPy environment. Smoke exercises both rollout directions, inverse replay, exact meetings, control networks and two model widths on tiny separate instances.

```sh
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python -m track_c.test_memory
sbatch --time=00:05:00 --cpus-per-task=1 track_c/memory.sh smoke
# Then use the optional notification environment variable as for C03.
sbatch track_c/memory.sh full
```

Under runs/JOBID the three seed folders hold compressed local tables. Resume on the same revision with the same interpreter and inputs. Reuse the JOBID directory when invoking each worker via `python -m track_c.memory DIR/SEED SEED full` under Slurm with BLAS thread caps. Never mix smoke and full folders. Each missing chunk is regenerated. Aggregation `python -m track_c.memory_report DIR` checks pair hashes across workers. Unset TRACK_C_RECIPIENT to avoid a repeat email. The hindsight selector's tabulated compute omits discovering the successful target and is not deployable.

## C08 · source-prefix Mathlib

On Euler set up a dedicated scratch folder, using a network-enabled transfer node or login node for downloads. The release archive and all eight Mathlib dependency revisions are pinned. The cache is the official release cache. Build and unpack jobs must succeed before proceeding. No REPL installation or access to the other team's local data is required.

```sh
bash track_c/stage.sh
sbatch track_c/mathlib.sh build
# Once the cache utility build completes
bash track_c/cache_transfer.sh
sbatch track_c/mathlib.sh unpack
# Once the test import passes
python3 track_c/test_prefix.py
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_route.py
sbatch --time=00:30:00 --cpus-per-task=2 track_c/prefix.sh smoke
# After reviewing smoke coverage and the regression tests
id=$(sbatch --parsable track_c/local_prefix.sh full)
sbatch --dependency=afterok:$id --kill-on-invalid-dep=yes track_c/prefix_report.sh "$id"
```

The same optional TRACK_C_RECIPIENT applies to the reporting job. All raw files stay under /cluster/scratch/$USER/lvr-track-c-437rc2/c08-JOBID. The job saves one JSON per file atomically, with a source digest and planned count. Successful files require every observer to report exactly once. Inspect failed file logs locally. Resume a timed-out batch with `sbatch track_c/local_prefix.sh full ORIGINAL_JOBID` on identical code after the previous allocation exits. For the report, depend on the new job and still pass ORIGINAL_JOBID. Never reuse a smoke folder as a full run.

The three shadow actions after the first six entries in the observer vector are solve_by_elim only, the simp probe and full grind. Entry 5 (one-based) is restricted grind. Both reports try the same seven early actions and stop at first closure. The two final tactics are counterfactual alternatives, each measured on the original goal. Disabling asynchronous elaboration makes the preceding file available. The observer adds a meta import. Compilation failure, timeouts, observer coverage failures and declaration mismatches are excluded by whole file. Use the aggregate attrition counts when interpreting results.

## C09 · selecting two tactics

Use the same NumPy environment. Submit `sbatch track_c/pairs.sh source track_c/runs/$source_id.raw` with the corrected C01S source-matched collection, and `sbatch track_c/pairs.sh mathlib "$id"` with the completed C08 collection ID. Either run writes track_c/runs/JOBID.json. Use an afterok dependency if collection is unfinished. Run the toy checks with `OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_pairs.py`. Array slots are zero-based in C01 menu order, followed by the probe. In Mathlib only, slot 4 is full grind. When controls tie on total solves the cheaper one sets the resource comparison.

The full-batch wrapper requests 60 GiB temporary space. It stages dependencies once on each allocated node. Generated source copies and per-file results remain in global scratch. The smaller smoke job can also run via local_prefix.sh when cold import latency dominates. LEAN_PATH is rewritten to point to the local release and packages. Source comes from the pinned Git tree. Keep the original scratch release for regeneration until analysis is complete.

## C10 · counterfactual replay

Use `sbatch track_c/diagnose.sh track_c/runs/$memory_id` on a completed C07 job. The script verifies all recalled 2k-controller decisions on both original out-of-distribution cells by outcome, checks root and exhaustive counts, and writes a new aggregate in track_c/runs. The training schedule uses twenty nonroot fractions. For the exhaustive point only, append any indices missed by rounding in increasing order. The other budgets never require those additional indices.

Use `sbatch track_c/local_prefix.sh guarded` for one allocation that automatically runs the four-file smoke first, asserts the manifest digest and 47 successful observer sites, then starts full collection under the same allocation ID. Smoke outputs have a separate -smoke suffix. The generated source folder must come after the Mathlib compiled library in LEAN_PATH. On shared storage, importing all of Mathlib can take many minutes. The instrumented files import only their own dependencies plus the observer.

## C11 · exact static cost envelope

Run `OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_frontier.py` to compare the subset recurrence and convex interpolation with brute force. After C09 submit `sbatch track_c/frontier.sh source track_c/runs/$source_id.raw $pair_source_id` or `sbatch track_c/frontier.sh mathlib $prefix_id $pair_mathlib_id`. The last argument is the corresponding C09 job ID. This refits the same networks to reconstruct per-file predictions. Any discrepancy in seed solve counts or mean work totals prevents a positive decision. The output stores both the oracle schedules and the model operating points. The static control is privileged and uses the evaluation outcomes.

## Upstream C00 follow-up at 1fc45e4

After fetching origin/main, run `python3 track_c/epoch_check.py` for two simulated regression checks on isolated extracts. For the four published functional cases only, stage the REPL next to mathlib4 in the pinned scratch tree.

```sh
base="/cluster/scratch/$USER/lvr-track-c-437rc2"
git clone https://github.com/leanprover-community/repl.git "$base/repl"
git -C "$base/repl" checkout --detach 7cd717a51e67c03a812db605c9a3478b3c1d6bce
sbatch --cpus-per-task=2 --mem-per-cpu=10G --time=01:00:00 --job-name=lvr-c00-repl track_c/local_prefix.sh c00
```

Use the same release preparation as for C08. This job archives the five relevant upstream files and relocates only the paths and Lake environment launchers in a disposable job directory. It imports no GPU stack. The Finset file hashes to the official dev pool. It is solely a reproduction of a published instrumentation fixture with no learned policy. The separate replay case uses a distinct root display on line 113 so skip deliberately yields a new child. No fixture outcome enters architecture selection.

## C12 and C13 · actual continuations and zero-refit count transfer

Use the same pinned Mathlib release and the complete C08 folder. The second batch verifies the first manifest hash before advancing to the next group of eligible files. Its regression first checks a composition that closes a previously inapplicable goal, a failed attempt, an early closure and unavailable syntax. Require at least three complete files among the four new integration files. Smoke and main records have distinct filename hashes. The analysis loader explicitly discards the first four manifest entries.

```sh
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_chain.py
id12=$(sbatch --parsable --job-name=lvr-c12 track_c/local_prefix.sh chain "$id")
for task in count chain_report; do
  sbatch --dependency=afterok:$id12 --kill-on-invalid-dep=yes --job-name=lvr-$task track_c/chain_report.sh "$task" "$id" "$id12"
done
```

Here id is the C08 collection ID. The optional second ID after it in the chain collection invocation resumes the original C12 directory on identical code. Use the original directory ID in the analyses. C12 uses zero-based menu indices in protocol order. K means keep, R means reset. Continuation labels are concatenated K then R. The final root action index 7 is the probe. Raw C12 records are in scratch. Both dependent jobs write aggregate JSONs in the ignored track_c/runs directory. No tally from the new files affects C13 calibration.

## C14 · single fresh replication

Use the C08 and C12 collection IDs for id and id12. On the same release the collector checks both original manifests before selecting the next eligible files. No classifier is fitted.

```sh
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_chain.py
id14=$(sbatch --parsable --job-name=lvr-c14 track_c/local_prefix.sh replicate "$id" "$id12")
sbatch --dependency=afterok:$id14 --kill-on-invalid-dep=yes --job-name=lvr-c14-report track_c/chain_report.sh replicate "$id" "$id12" "$id14"
```

The optional fourth argument after replicate in the collector resumes a previous C14 directory subject to unchanged checksums. Use its original ID for analysis. In the output AK and AR prepend aesop to keep and reset, AG uses aesop then grind. The static envelope at AK uses up to three different root calls, including early stop and randomized mixtures. When work exceeds the maximum useful fixed-list budget the comparator saturates at maximal coverage.

## C15 · direct and factorized proof yield

Run after the three collections, with the same original collection IDs as C14. The toy check includes central differences of every gradient, file-pair weighting against explicit comparisons, ties, missing survivors in a resampled file and a small end-to-end example.

```sh
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_yield.py
sbatch --dependency=afterok:$id14 --kill-on-invalid-dep=yes --job-name=lvr-c15 track_c/chain_report.sh yield_rank "$id" "$id12" "$id14"
```

The test population is the same as C14. Only the C12 group supplies labels for fitting. The final array in the output holds exclusive solves, raw heartbeats and nanoseconds. Add early costs to any interpolated tail point. The time control uses the observed grind heartbeat count. Model feature timing includes both train and test vectorization from precomputed tags. The script checks for STOP or PAUSE between epochs and during neighbour queries.

After fetching b2396a5, run `python3 track_c/setup_check.py` to verify the second C00 patch and reproduce the disappearing file setup counters. The test reads the pinned Git blobs and uses a temporary directory.

## C16 · crossing identity and a symbolic lower bound

From repo root in the numpy environment run the following.

```sh
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python -m track_c.test_identity
smoke=$(sbatch --parsable --time=00:08:00 --job-name=lvr-c16-smoke track_c/identity.sh smoke)
sbatch --dependency=afterok:$smoke --kill-on-invalid-dep=yes track_c/identity.sh full
```

Each mode generates common evaluation pairs once, then launches three single-thread seed workers. The script saves only the aggregate summary.json to be copied from track_c/runs/JOBID. Other JSONs there are local checkpoints. Means are per problem. Both means solved by the first pass or the fallback. Calls count nonempty decision points, scored counts neural rows, candidates includes symbolic comparisons. HR and HE reuse R and E without training again. The same training generation time is listed for each configuration, once per seed. Smoke uses 12 disjoint small problems and a width-eight model. It checks transport by recomputing the entire matching after every E and H step. The full grid instead verifies paths by replay and relies on the tested local update.

## C16V · certificates and stronger symbolic control

Use `sbatch track_c/certify_identity.sh 25317329` replacing the numeric ID by that of the full C16 grid. The evaluation SHA, primary E outcomes and per-problem equality checks must pass. Timing differences from a fresh C16 grid are allowed. The same Lean executable and proof templates are used as in C05.

## C17 · source-prefix rewrite transfer

Use the same release as C08. The inventory examines syntax only and precedes the protocol freeze. No target or action information leaves scratch except the aggregates.

```sh
python3 track_c/test_rewrite.py
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_rewrite_report.py
sbatch track_c/rewrite_plan.sh
check=$(sbatch --parsable track_c/rewrite_check.sh)
rw=$(sbatch --parsable --dependency=afterok:$check --kill-on-invalid-dep=yes --job-name=lvr-c17 --cpus-per-task=3 --mem-per-cpu=6G track_c/local_prefix.sh rewrite)
sbatch --dependency=afterok:$rw --kill-on-invalid-dep=yes track_c/rewrite_report.sh "$rw"
```

An optional collection ID after rewrite resumes the same directory with matching checksums. The toy regression checks both orders, successful direct closure, an unknown name and an ineligible non-equation. The scorer gets only the two post-rewrite expression tapes. Training reuses the optimizer from pairs.py with one sigmoid output and a dense 32-column feature matrix. No learned tactic generation or raw term text enters network inputs.

## C18 · projected braid costs and cross-group testing

Run `OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python -m track_c.test_project` and `sbatch track_c/project.sh 25317329`, substituting the full C16 output directory ID. This reuses the earlier evaluation manifest for B+4 pair exclusions only. The job generates new pairs once, rebuilds the three frozen E models and times all six methods per seed. P and H denote A* with projection and weighted crossing bounds, respectively. Greedy denotes C16 H. A suffix E on an A* arm orders newly generated siblings before insertion. The two greedy baselines have depth caps per direction and the same overall maximum of 320 never binds. Their 40-expansion counts exclude successes after 40 combined steps. All times use full rollouts. Raw checkpoints stay in the ignored job folder.

## C19 · live extraction, dispatch and clean Lean prefix verification

Use the C08 release. The two arms run in separate Lean processes on exactly the same source. The clean verification path removes the instrumentation import and its directory from the Lean path, uses the original prefix and replaces the proof with the one claimed action. It uses the standard heartbeat settings. Wall estimates are summed process times, excluding SHA checks and coordinator work.

```sh
python3 track_c/test_gate.py
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_gate_report.py
check=$(sbatch --parsable track_c/gate_check.sh)
id19=$(sbatch --parsable --dependency=afterok:$check --kill-on-invalid-dep=yes --job-name=lvr-c19 --cpus-per-task=3 --mem-per-cpu=6G track_c/local_prefix.sh gate)
sbatch --dependency=afterok:$id19 --kill-on-invalid-dep=yes track_c/gate_report.sh "$id19"
```

An optional argument after gate resumes that collection by ID if the observer and sources match. Use the original directory ID for reporting. The clean process for an identical success is run once and charged to each policy. Gate feature work includes generating all C08 tags, including repeated hypothesis constants, and discarding the two metadata tags for the decision.

## Regression suite

After setting up the numpy environment and fetching the upstream revisions used for the C00 tests, run `sbatch track_c/check.sh`. It checks all shell scripts, the Python toy tests, pinned extractor and epoch reproductions and report formats. Actual Lean process tests are included in the study-specific launchers. Tests in this suite need no experiment data or logged outcomes.

## C20 · conditional two-call allocation

Use `OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_utility.py` then `sbatch track_c/utility.sh "$id" "$id12" "$id14"` with the C08, C12 and C14 original collection IDs. The test checks numerical loss derivatives, direct enumeration of 65 permitted policies, charging only executed calls, and a small complete training and bootstrap run. The report's first-action frequencies use stop followed by C12 menu order. A minus-one in a list means no action. Prices are in proofs per single raw heartbeat. The reported overhead includes the entire feature pass for learned arms. The policy changes no underlying tactic output.

## C21 · new-file dispatch and verification-aware static envelope

Use the pinned Mathlib release. Only the manifest from C19 is needed to exclude all its files. The inventory command reports the full count before reserving the last 501 files.

```sh
sbatch track_c/inventory.sh "$id19"
python3 track_c/test_dispatch.py
OPENBLAS_NUM_THREADS=1 track_c/runs/venv/bin/python track_c/test_dispatch_report.py
check=$(sbatch --parsable track_c/dispatch_check.sh)
id21=$(sbatch --parsable --dependency=afterok:$check --kill-on-invalid-dep=yes --job-name=lvr-c21 --cpus-per-task=3 --mem-per-cpu=6G track_c/local_prefix.sh dispatch "$id19")
sbatch --dependency=afterok:$id21 --kill-on-invalid-dep=yes track_c/dispatch_report.sh "$id21"
```

To resume append the original C21 directory ID to the dispatch command. Use that ID as id21 in the analysis. The census menu is reported in index order. The report compares B to the best mixture of fixed lists with all orderings and earlier stops allowed. For each file the two live processes and census share clean replays of identical claimed successes. Each comparator pays independently for the checks implied by its own sequence of actions. Independent prefix compilations have the original Lean settings. Compiler startup and earlier declarations can dominate verification time. No prefix cache is simulated.

Run `sbatch track_c/check_clean.sh c19 "$id19"` or `sbatch track_c/check_clean.sh c21 "$id21"` for a bounded diagnostic of unsuccessful clean checks. The output stays in the ignored job folder. The per-file setup acceptance test `python3 track_c/test_setup_log.py` needs the upstream b692988 Git object. It uses no production checkout or source records.

## C00P · source placement audit

Use `site_guard.patch_safe` for future source experiments and validate the complete declaration separately. The old `prefix.patch` is preserved for reproduction. A nested haveI proof can pass the name and local kernel checks. The newer token filter is conservative and does not replace syntax-aware parsing.

```sh
python3 track_c/test_site_guard.py
sbatch track_c/site_guard.sh "$id" "$id12" "$id14" "$rw" "$id19" "$id21"
```

This reads the six manifest files and a fresh pinned source archive. The only logged summary counts are from source syntax. An ignored job-local JSON identifies the flagged sites for sensitivity analysis.

The C00P sensitivity jobs use the same six IDs, audit being the ID of the source-only scan.

```sh
for mode in primary early fit; do
  sbatch track_c/sensitivity.sh "$mode" "$audit" "$id" "$id12" "$id14" "$rw" "$id19" "$id21"
done
sbatch --dependency=afterok:$c21report --kill-on-invalid-dep=yes track_c/sensitivity.sh late "$audit" "$id" "$id12" "$id14" "$rw" "$id19" "$id21"
```

Here c21report is the original C21 analysis ID. Primary recomputes C13, C14, C17 and C19. Early refits C08, C09 and C11. Fit retrains the C12, C15 and C20 models. Late replays C21. Filtering occurs after original fingerprint deduplication and overlap removal, preserving the original cohort apart from flagged sites. The earlier calibration is retained for C13 and C14. Full file timing cannot be reconstructed for filtered C19 and C21. Report only the tactic and verification time comparisons from the sensitivity analysis.

## C00S · proof span cross-check on already observed files

Use the same Lean release and scratch preparation as C19 and C21. Set id19 and id21 to the two collection job IDs with their original manifests. The fixture alone needs only the installed Lean release. The Mathlib check includes the fixture and tests.

```sh
sbatch track_c/span_check.sh
sbatch --job-name=lvr-c00s --cpus-per-task=1 --mem-per-cpu=8G --time=00:45:00 track_c/local_prefix.sh span "$id19" "$id21"
```

The second command stages the pinned source tree and dependencies. It reads the known failures and a fixed sample of old files, never the uninstrumented reserve. It recompiles their original proofs after adding one observer import. The observer reads outer theorem positions and delegates to ordinary elaboration. It never runs a tactic portfolio. The job writes an aggregate to track_c/runs/JOBID.json and per-file labels in scratch under c00s-JOBID. Check known_detected, compilation status, missing positions and unflagged differences before interpreting. This is a diagnostic for the placement of an observation. It supplies no certificate of a replacement proof.

## Final integration · 128 declarations, CPU only

See [the integration report](../reports/track_c/INTEGRATION.md) and [Ribeiro review](../reports/handoff/reviews/2026-12-19_c21_control.md). This is a fixed instrumentation fixture. Use a clean checkout, Python 3.10+ and the pinned Mathlib, Lean and REPL. No training traces, model checkpoint, GPU, Torch import or external service is required for the pilot. Run from the repository root. Use a **new** output directory for every invocation. Preserve failed output directories locally for audit.

### Native harness on Ribeiro

Requires the existing [M4 environment](../reports/environment.md) under /tmp/lvr-spongn. Pin Lean 4.37.0-rc2, Mathlib 0c200c9b54fe785fbaeea52be8f47c60245788bc and REPL 7cd717a51e67c03a812db605c9a3478b3c1d6bce. The launcher uses the same lake environment and full-file verifier as M4. The source hashes and exact declaration manifest are checked before starting Lean. No arguments can select other files, a model or atomic mode.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LEAN_NUM_THREADS=1
python3 track_c/test_pilot.py
python3 track_c/test_pilot_feedback.py
out=/tmp/lvr-spongn/track-c-integration-$(date +%s)
python3 track_c/pilot.py "$out"
python3 track_c/pilot_validate.py "$out"
```

### Euler reproduction

Use the C08 release preparation above and the REPL checkout at the pinned revision under the same scratch root, as in the C00 regression. The runner builds the REPL on job-local storage. As in C00, a disposable git archive uses the staged binary, library path and temporary-file root in place of Ribeiro paths and lake env. No edits to the checked-out harness. Wait for the job to complete before validation.

```sh
mkdir -p track_c/runs
id=$(sbatch --parsable --job-name=lvr-hv2-pilot --cpus-per-task=2 --mem-per-cpu=10G --time=01:10:00 track_c/local_prefix.sh pilot)
# After COMPLETED
python3 track_c/pilot_validate.py "track_c/runs/pilot-$id"
sacct -j "$id" --format=JobID,State,Elapsed,TotalCPU,MaxRSS
```

An optional first-file feature smoke check uses `sbatch track_c/pilot_smoke.sh`. For regression, supply the NumPy environment described above for track_c/check.sh and a separate CPU Python with pytest, NumPy and Torch via REGRESSION_PYTHON. Run `sbatch track_c/regression.sh`. The default second environment is track_c/runs/regression/bin/python. The original C00 negative control reads 8053b2c. Its successors also use historical commits. Fetch full history before running that suite.

### Input and output contracts

* `pilot_files.json` contains paths, eligible counts and source digests only. Regenerate with `python3 track_c/pilot_manifest.py "$base/c08-$id08/manifest.json"` against the original manifest. Take the first eight main files with 20–30 legacy starts after the four smoke files, then the first 16 C00P-safe starts by line in each. Recheck both project split functions and the pinned 128-row digest. The 501 reserved files have at most seven starts. No locked evaluation is an input.
* `manifest.json` fixes the denominator. `run.json` records revision, seed and original harness digest. `setup.jsonl` is the upstream append-only transaction log. `files.jsonl` records startup, sidecar, setup, probes, planning, search, verification and per-file elapsed. The compiler observer runs only on an isolated copy. It identifies outer theorem value offsets and counts constants before the original tactic. The live root must have a v2 prefix handle, identical tactic boundaries and matching pretty-printed goal on skip. Missing or stale handles cannot fall back to v1. After a restart the next occurrence requires a new transaction and root probe.
* `slates.jsonl` records the goal, count, complete candidate list, occurrence rank, duplicates, fixed plans and zero generator/retrieval costs before calls. `calls.jsonl` contains one row per occurrence with an explicit unavailable status when needed. Join on file, decl_line, node and id. Sequence is one-based. Each observed candidate gets a fresh one-expansion M4 search at the same root. Retain duplicate and post-closure attempts. Applicability records a non-error response, progress a distinct successor or claimed closure, and verification a separate full-file check. Feedback is the complete response returned by the bridge, which can reduce an error to its first diagnostic.
* `results.jsonl` records the probe and ordered replay for every planned root. Stop each replay on verified closure or an unknown outcome. Policies reuse physical calls. Never add their costs together. The iid control draws from the five tactics with replacement under the same planned call cap as C21. Different tactics have different elapsed costs. Replaying a matched cap does not match compute.
* `summary.json` adds build time, driver elapsed through reconciliation and child peak RSS. Lean time is inside search time. Feature extraction is inside the isolated sidecar. File clocks include all component timers except the one-time build. Slurm elapsed additionally covers staging and the REPL build. Only share aggregates. Keep the ignored raw traces and full Lean diagnostics local.
* `pilot_validate.py` checks the frozen manifest, exact per-occurrence coverage, call ordering, prefix epoch consistency, closure checks, replay and timing. Unavailable rows stay in the denominator. Inspect coverage, error kinds, unavailable probes and rejected claims even when validation succeeds. A partial or aborted run without a summary is incomplete.

### Optional future H1/H2 interface

`pilot_slate.sample_policy` consumes an existing policy object with the M4 sample interface. Its timer includes any internal retrieval. The production sampler deduplicates and can suppress unfinished decodes. The adapter explicitly marks that boundary. For raw generation coverage use `pilot_feedback.capture_draws` upstream of deduplication with one status per draw, separate disjoint timers, seed, log probabilities and decode metadata. Call `memoryless` before seeing outcomes for logp, lexical-then-logp and random permutation controls. Supply only names available at the prefix. A permutation is distinct from independent generator draws. Preserve the latter separately. `fallback_plans` offsets generator IDs for a common fallback after any automation prefix. `feedback_prefix` consumes only prior executed events from a single branch for explicit and shuffled controls. For unrelated history use a declared disjoint train donor. Never feed future outcomes to a policy. These are reusable interfaces with fixture tests. No model or learned feedback controller ran in this check.

### Recovering an unavailable observer

If a later declaration breaks the isolated observer, the runner permits a single feature-only prefix retry. The outer parser must supply a unique direct body for the last selected declaration, with matching offsets, and every compiler error must be strictly later. Recompile through that body and use only the successful output. The audit records the original errors under observer_retry. Both feature attempts count toward sidecar time. M4 still supplies the actual prefix handle and verifies every closure against the entire original file.

For an already completed older run, pass `--recover OLD_OUTPUT` to pilot.py or append it after `pilot` in the Euler sbatch command. This can recover only entire files with zero attempted tactics and no features. Parent scope and summaries must reconcile before copying any rows. Every file with previous calls is carried forward unchanged. No outcome-based rerun or file substitution. The new directory contains the combined logs, parent summary hash, parent elapsed time, discarded file time and summed driver cost. Keep both directories and add the two scheduler times for incurred cost. A fresh run of the final code handles eligible observer errors inline and needs no recovery flag.
