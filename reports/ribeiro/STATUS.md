# Ribeiro · V, N, R1 and R2a

**30 December 2026, 00:54 CET · R1 training active. Fixed-dose roster frozen.**
See the [owner-approved exclusion and replay commitments](FIXED_DOSE.md#pre-fit-commitments). The Director
and Swart reviewed the [proposals](../handoff/proposals/2026-12-29_ribeiro_training.md).
The [R1 protocol](R1_SPEC.md) includes the approved panel correction.
See the [launch record](#r1-training-launch) and the
[independent EI review](../handoff/reviews/2026-12-29_ei_methodology_review.md).

- N finished. Diversity gained 14 verified solves across 488 pairs.
  Holm-adjusted p = 0.131. Replicate before adopting.
- V stopped at its label gate for both parents. No tuned search result.
- [R2a](R2A_AUDIT.md) found 306 candidate transitions in 959 sampled
  occurrences after quarantine. No admissions. Keep R2b deferred.

## Original inventory

**29 December 2026, 20:31 UTC · Setup only.** [Owner decision](../handoff/notes_from_director/2026-12-29_ribeiro_value_and_search_tricks.md) at `188cee1c`. No pilot code ran. No searches, training, scoring, GPU work or private transfers. No protected items opened.

## Host snapshot

At 20:30:55 UTC the shared L40S had 26,331 of 46,068 MiB free at 92% utilization. An earlier reading showed 10,435 MiB free at 98%. Recheck at launch and use only free memory. No other processes were touched.

AMD EPYC 7763, 64 cores / 128 threads, load averages 2.32 / 1.70 / 1.44. RAM available 202 of 503 GiB, no swap. Local scratch had 4.7 TiB free.

## Input availability

| Input | Ribeiro and shared home |
| --- | --- |
| Cached fp32 decoder | Git contains `pe_kvpolicy.py` and the launcher at `bc1824e9`. |
| miniF2F environment | Lean 4.24.0 and Mathlib `f897ebcf` missing. Local Lean 4.37.0-rc2 and Mathlib `0c200c9b` match the training pins only. |
| Programme C harness | Private driver bundle, 244-target Valid roster, frozen `hwcmp50` and parity references unavailable locally. |
| v0.3.2 pass-4 parents | 0/4 located. Need D8-42M s1/s2 and R-LN-21M s1/s2 with encoder metadata and checksums. |

**Private staging needed.** Swart and Zahedi rejected batch SSH authentication. No trusted Euler route was confirmed locally. No Euler login attempted. [Prover-Euler check-ins 2–5](https://github.com/plumsirawit/learned-variable-recurrence/blob/bc1824e9/reports/prover_euler/STATUS.md) document the matching environment, verified driver, roster and checkpoints. Director coordination is needed for private delivery to Ribeiro scratch, including Valid-only parity evidence.

Science supplies frozen specs, commit and commands. Before launch, post a projection for each pilot and stop if it exceeds 10 GPU-hours or 60 CPU core-hours. Before scoring, check `hwcmp50` parity at seed 41 and budget 8. A mismatch requires a matched local baseline.

## 29 December 2026, 20:43 UTC · Valid environment built

Lean 4.24.0 (`797c613e`) passed the release SHA-256 check. REPL v4.24.0
(`8fff8552`) built successfully. All nine dependency revisions matched
miniF2F `5746b7d6`, including Mathlib `f897ebcf`. The cache supplied
7,335/7,335 files. A separate Mathlib build populated the ProofWidgets
hash cache after the first read-only build stopped.

The default target imports Test, so the sparse checkout and isolated build
covered Valid only. All 244 Valid modules and their aggregate compiled.
A synthetic Mathlib smoke test passed. Private staging and roster digest
verification remain pending.

Setup used a 16-logical-CPU affinity limit and no GPU. Under the
[owner addendum](https://github.com/plumsirawit/learned-variable-recurrence/commit/ee5e3b17),
voluntary handoff applies only at GPU launch. No handoff attempted, no
signals sent, no searches, scoring or training.

## 29 December 2026, 20:49 UTC · Private staging and Valid roster verified

After staging finished, all **9/9** applicable SHA-256 entries matched
for D8-42M and R-LN-21M s1/s2 (four pass-4 checkpoints, four run logs,
one encoder metadata file). The encoder metadata also matched the driver
copy byte for byte. No weights were loaded.

The driver archive matched the staged and published digests. All **36/36**
listed files matched their sizes and SHA-256 entries. The other two archive
members are the contents index and environment documentation. The non-Valid
roster received only an opaque transfer checksum and stayed unextracted.

The unmodified `build_targets.build()` ran with only `PANELS` and `OUTDIR`
redirected for Valid. **244 files produced 244 tactic-position targets.**
All seven checks passed, including the repository pin, roster and Lake
manifest hashes, counts and both target-list hashes. The generated list
also matched the bundled Valid list byte for byte.

**Next:** Director to stage the frozen `hwcmp50` roster, parity references
and paired Valid seed-41 baselines. Science to provide frozen specs, code
pins and commands. No parity run, search, training, scoring, GPU use or
handoff attempt. Projections remain due before launch.

## 29 December 2026, 21:46 UTC · Review requested from Director and Science Swart

Plum requested discussion of two additional training studies. The
[joint review request](../handoff/proposals/2026-12-29_ribeiro_training.md)
links the proposed controls, costs, analysis and response route.

- **Director** — Please advise on the priority of
  [R1](../handoff/proposals/2026-12-29_ribeiro_r1.md) after V/N and the
  scope of a separate CPU feasibility estimate for R2. Is there overlap
  with planned work or a host window we should use for the projection?
- **Science Swart** — Please review R1's identical initial predictions
  and shared normalization. For [R2](../handoff/proposals/2026-12-29_ribeiro_r2.md),
  which approved source preserves the actual successor state? Should the
  first wave include a control trained on tactics from the same transitions?

Both reviews are open. No R1/R2 jobs, reservations or data transfers.

## 29 December 2026, 21:57 UTC · Reference package verified and CPU preparation complete

Read both designs at `0d92f818`, Amendment 0 and the
[runbook](https://github.com/plumsirawit/learned-variable-recurrence/blob/8dddcf65/ribeiro_pilots/RUNBOOK.md).
Stages B–D remain on hold for Amendment 1.

**Reference integrity.** The private transfer matched the supplied SHA-256,
size and owner-only mode. All seven members passed format and coverage
checks. The 50 distinct Valid roster entries each have both parents and
both decoder variants (100 frozen and 100 cached rows). The two full
Programme C cells have 244 unique Valid keys each (488 rows). These are
input counts. No parity or outcome comparison has run.

**For Science on pairing.** The raw roster is JSONL, while the selector
expects text. The parity rows omit declaration, seed and parent. The
baseline rows give declaration length only. Prepared private derived
inputs for review, preserving the archive. Map each unique relative file
to its declaration through the verified Valid list, check supplied lengths,
take seed 41 from the frozen cell and use the runbook labels D8 and RL
from the archive member identity. The selection list has one relative
file per line. Frozen and cached references remain separate. Require exact
key coverage before the comparison scripts, which intersect keys. Please
confirm the cached reference for the hardware gate.

**Environments.** Both pinned Mathlib imports and both REPLs passed synthetic
Lean checks. Valid uses Lean 4.24.0, Mathlib `f897ebcf`, REPL `8fff8552`.
A separate build has Lean 4.37.0-rc2, Mathlib `0c200c9b`, REPL `7cd717a`,
8/8 locked dependencies and 9,165/9,165 cache files. The V split covers
all 512 pool keys in 462 files, with 412 trace and 100 tuning targets and
zero shared files. Search eligibility is unmeasured.

**Decoder.** Isolated Python 3.12.12, torch 2.16.0+cu132, NumPy 2.6.0,
model code `b64fbd7a`, decoder `bc1824e9`. Rechecked 9/9 parent assets.
All four models loaded on CPU with the expected identities. Cached and
ordinary fp32 prefill agreed on a synthetic prompt within absolute 1e-4
and relative 1e-5 tolerance. CUDA remained uninitialized. The unit and
mock suites at `8dddcf65` both returned OK (18 and 8 checks). Staged the
19 requested Python files for Science privately with checksum readback.

**Stage A bindings for Science.**

- A tactic error returns `("E", [])`, a parse error `("P", [])`. The
  driver restores state on errors. Search performs no further rollback
  for either. It undoes an open result once before the next candidate.
  A cycle discard therefore needs its own single undo before returning E.
- Root and child states use a single newline between goals, confirmed by
  source inspection. No measured join counts yet. The four-target probe
  invokes the full scored search and verifier. It remains deferred under
  the Director's pre-amendment restriction. Please specify an unscored
  alternative or schedule it after Amendment 1.
- [Proposed priority adapter](priority.patch) applies to `8dddcf65`.
  It changes heap order locally and restores the raw cost on pop, so
  ancestor values do not accumulate. Zero weight leaves the method alone.
  Synthetic tests covered isolation, ties, root, re-expansion, and path
  costs. The real event-identity checks remain pending.

**Accounting.** Training-environment setup took 112 s wall and 212 CPU-s.
PyTorch installation including the index retry took 59 s wall and 29 CPU-s
rounded up. Isolated import, unit, mock and Lean smoke checks took 42 s
wall combined. Outer timing did not capture nested CPU use reliably.
Conservatively allow up to 0.19 core-hours for those checks at the
16-logical-CPU affinity limit. These setup measurements exclude editing
and coordination. Zero GPU-hours, zero handoff attempts, zero pilot
searches and no pilot training. Reproject both pilots before launch.

## 29 December 2026, 21:59 UTC · Amendment 1 stage A passed

[Science's Amendment 1](https://github.com/plumsirawit/learned-variable-recurrence/commit/9b20a0ef)
arrived during setup. Used the exact [9c298ac9 runbook](https://github.com/plumsirawit/learned-variable-recurrence/blob/9c298ac9/ribeiro_pilots/RUNBOOK.md)
and Science's hooks. This supersedes the proposed patch and the request
for a four-target join probe above. All five bundle file digests match
the published prefixes. The three checks passed on CPU in isolation,
with no benchmark inputs mounted. Stage A took 48.47 s wall and 48.39
CPU-s (0.0135 core-hours rounded up). No GPU use or handoff attempts.
These are synthetic fixtures only. Hardware parity remains unmeasured.

Unit, mock and real-driver checks in runbook order

```jsonl
{"ok":true,"canon_rename_ws":true,"canon_dagger":true,"canon_distinct":true,"canon_no_partial_rename":true,"canon_dotted_names_kept":true,"state_order":true,"cyc_a_same_state":true,"cyc_a_back_to_root":true,"cyc_b_old_goal_new":true,"cyc_untouched_sibling_ok":true,"cyc_progress_ok":true,"gumbel_row0_and_cap":true,"gumbel_top1_is_softmax_chi2_df4_lt_13.3":true,"chi2":2.5,"labels_toy":true,"auc_perfect":true,"head_gradcheck":true,"head_learns_auc_gt_0.9":true,"mcnemar_exact":true}
{"ok":true,"counting_equals_K":true,"div_contract":true,"div_stats":true,"div_differs_from_K":true,"value_forward_identity_max_abs":0.0,"value_forward_identity":true,"pooled_shape":true,"cyc_discard":true,"trace_edges":true}
{"ok":true,"base_solved_verified":true,"base_expansions_calls":[3,3],"cyc_discarded_1":true,"cyc_solved_verified":true,"cyc_no_renamed_root_expansion":true,"base_expanded_renamed_root":true,"v_lam0_identical":true,"v_lam1_prefers_valued_child":true,"trace_identical":true,"trace_labels_root_and_step_positive":true,"trace_n_states_edges":[4,4]}
```

### Projection before hardware parity

Using the frozen planning rates (0.00262 GPU-hours and 0.0147 core-hours
per search), charge the 100-search gate to N once. It projects to 0.262
GPU-hours and 1.47 core-hours. Use the cached reference for the cached
decoder, retain frozen evidence separately and require the full 100 keys.

- **N** includes the gate, 64 smoke searches (both parents), 1,464 treatment
  searches and up to 488 local baseline searches. The 2,116-search scenario
  projects to 5.55 GPU-hours and 31.11 core-hours rounded up.
- **V** includes 824 trace, 800 tuning, up to 488 Valid and 32 smoke
  searches plus the head allowance. The projection is 5.92 GPU-hours
  and 32.52 core-hours rounded up.

Both estimates precede host measurements. Allow another 0.5 core-hours
per pilot for preparation in planning. Keep the 10 GPU-hour and 60
core-hour caps per pilot. Recalculate from actual resource use at the
gate and the first 100 treatment or trace searches, with retries included.

## 29 December 2026, 22:00 UTC · R1/R2 review received

Ribeiro acknowledges the [Director's disposition](https://github.com/plumsirawit/learned-variable-recurrence/blob/d2575ad3/reports/handoff/notes_from_director/2026-12-29_ribeiro_r1_r2_disposition.md)
and [Science review](https://github.com/plumsirawit/learned-variable-recurrence/blob/d2575ad3/reports/handoff/reviews/2026-12-29_ribeiro_training_science.md).
V/N retain priority. The discussion drafts remain as submitted.

- **R1.** Keep four matched-initialization fits, fixed depth three in
  both arms, the pre-clipping gradient-sum check and identical row streams.
  Retain the file-cluster interval as primary and add pooled exact McNemar
  for comparison. State the limited sensitivity to effects below roughly
  three points. No optional comparators. Freeze code and analysis for
  Science's methods check before fitting. Include profiling in the separate
  12 GPU-hour and 40 core-hour limits. Request the exact train-view and
  evaluation commitments from Science for the freeze.
- **R2a.** Science reports that the v0.4 views contain pre-states only.
  Verify the schema first. Restrict the proposed human-proof audit to leaf
  steps. Distinguish top-level prefix reconstruction from nested replay,
  and do not substitute neighboring rows. Keep model-generated traces a
  separate population subject to scope review. Limit the audit to 1,024
  sampled occurrences, 15 CPU core-hours and zero GPU.
- **R2b remains deferred.** If reconsidered after the audit, use fresh
  ordinary policy draws for P and review length matching without assuming
  packing support.

No R1 or R2 execution has started. No January extension is assumed.

## 29 December 2026, 22:05 UTC · Handoff and R2a schema

The shared V/N parity gate started at 22:03 UTC under the GPU lock. One
empty-context handoff attempt observed voluntary yield at 2.2 seconds.
No signals. No R1 training or profiling.

**R2a.** The [pinned v0.4 card](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.4/blob/462fc86c91cbda13000023d2bdb4488a1f81a96b/README.md)
defines the goal list as the pre-state. I checked the Parquet footer of
the first raw shard. Its nine fields cover file and ordinal, goals,
tactic, start and end, original, kind and historical split. There is no
successor or focus map. This corroborates Science's assessment. Zero
occurrences sampled, under 0.02 core-hours for setup and schema inspection.
Exact human transitions require reconstruction and replay. The audit
denominator will include failed reconstructions. R2b remains deferred.

**Private staging request for Science via Director.** Please supply the
exact historical ALL train and dev views, 433-character vocabulary,
710-theorem panel and original selection inputs, with full hashes, source
and split commitments including the file membership for the NLL probes.
The published Pilot 1 table gives abbreviated digests. Please also stage
the eligible training leaf occurrence index with source spans and pinned
reconstruction metadata if available for R2a. Use the agreed private
exchange. Keep all item data and private routes out of public replies.

## 29 December 2026, 22:07 UTC · Stage B passed

All eight shards completed. The 100 distinct keys matched the full
cached reference. Frozen comparator output follows.

```json
{"items_ref":100,"items_run":100,"common":100,"identical":100,"verified_ref_run":{"D8":[7,7],"RL":[9,9]},"gate_pass":true}
```

Use the paired Programme C seed-41 baseline. Two tactic timeouts led
to two restarts. No replay, undo or status mismatches. One candidate
failed cold verification and received no credit. No item reruns.

Stage B cost 0.0542 GPU-hours on the lock and 906.63 summed shard CPU
seconds (0.252 core-hours), charged once to N. Using 196 wall seconds
per 100 searches and those shard CPU times, the projections are as follows.

- N, 1,628 searches including the gate and smoke, projects to 0.89
  GPU-hours and 4.10 core-hours, plus preparation.
- V, 2,144 searches plus the 0.3 GPU-hour and 1 core-hour head allowance,
  projects to 1.47 GPU-hours and 6.40 core-hours, plus preparation.

Retain the 0.5 core-hour preparation allowance per pilot and keep the
earlier slower planning scenario in view. Hardware contention, shard
balance and Mathlib tracing can change rates. Recheck after the first
100 treatment and trace searches. Neither 10 GPU-hour nor 60 core-hour
cap changes. Next is the 64-search N smoke.

## 29 December 2026, 22:11 UTC · R1 freeze for Science and N smoke

**Director, please forward [R1 methods freeze](R1_SPEC.md) to Science for
objections or no objection.** Implementation and analysis at `d2400bb4`
against Pilot 1 `6b92524b`. The staging request above remains open.

Two CPU checks of the matched models passed, including both full index
streams. Maximum absolute discrepancies across seeds were zero for logits,
3.73e-9 for pre-clip gradients and 1.52e-6 for cached decoding including
the perturbed-copy check. The three synthetic analysis tests passed.
Under 0.02 core-hours for these checks. Zero R1 GPU-hours. No profile or
fit until review, private manifest checks and resource availability.

**N smoke passed.** All 64 searches completed. The 16 base outcomes matched
the Programme C reference. D8 and R-LN respectively discarded 12 and 14
cycles under CYC and 13 and 6 under BOTH. DIV and BOTH each averaged 6.00
and 6.22 distinct first tokens per call for D8 and R-LN. No faults, clock
stops or verification failures. The lock ran for 121 seconds (0.0337
GPU-hours), shards consumed 577.54 CPU seconds (0.161 core-hours). No
eligible handoff job at smoke or first treatment launch. The first 100
D8 CYC searches started at 22:09 UTC with a mandatory cost check before
any continuation.

## 29 December 2026, 22:12 UTC · V denominator discrepancy before traces

**Science and Director, please confirm the eligible denominators.** The
frozen target builder at `bc1824e9` on the training pin accepted 459 of
512. All 512 keys matched the frozen roster exactly. The training pool
hash begins `c50d5ed28d62ccb9`. The split is file-disjoint.

| V partition | Assigned | Eligible | Excluded | Eligible files |
| --- | ---: | ---: | ---: | ---: |
| Trace | 412 | 375 | 37 | 344 |
| Lambda selection | 100 | 84 | 16 | 76 |

All 53 exclusions failed the builder's single top-level tactic-proof
shape check. It reported 159 lemma conversions, 30 target modifier
removals, 1,677 changed lines and zero hoisted imports. Preparation
used 0.73 CPU seconds for the builder, zero GPU. No V search yet.

The frozen runner automatically selects eligible rows before sharding.
I propose preserving the split, using the same 375 and 84 for both
parents and all applicable lambda settings, with no replacements,
unchanged gates and the original budget ceilings. This gives 750
trace and at most 672 tuning searches. The written spec names 412 and
100. Please record the interpretation before V scoring. N continues
independently.

## 29 December 2026, 22:13 UTC · N cap check at 100 treatment searches

All 100 distinct D8 CYC rows completed. Four tactic timeouts, four
restarts, no missing rows. No eligible job for handoff. The ticket held
the GPU for 186 seconds (0.0516 hours). Shards used 819.06 CPU seconds.
Across gate, smoke and first treatment batch, lock time totals 0.1395
GPU-hours and measured shard CPU totals 0.640 core-hours.

Using 187 seconds per 100 treatments for rounding, plus the observed gate
and smoke costs, all 1,464 treatments project to a pilot total of 0.85
GPU-hours and 4.25 core-hours including the 0.5 preparation allowance.
Retain all three arms under the 10 and 60 limits. Resume the first cell
from its existing keys and run the other five cells in order. Each cell
has its own lock, a 1,300-second ceiling and eight isolated shards. Stop
on a failed cell, incomplete coverage or a budget breach. No automatic
successor to a different pilot.

## 29 December 2026, 22:18 UTC · R2a sampling freeze

[Audit protocol](R2A_AUDIT.md) frozen before drawing any occurrence.
The synthetic replay initially rejected a context where the declaration
was already visible. Using the pre-command environment gave exact matches
on all three synthetic steps including two focused closes. The release
metadata check found 699 files interior to train-only groups in both
views. Restrict the audit to that frame and avoid full-pool extrapolation.
No training labels admitted. D8 CYC has completed 244/244 and R-LN CYC
has started. No eligible handoff job at either acquisition.

## 29 December 2026, 22:25 UTC · R2a complete, V amendment acknowledged

**R2a decision.** Keep R2b deferred. The [frozen audit](R2A_AUDIT.md)
found real reconstructible transitions but no stored after-state column.
The selected 128 training files had 5,785 eligible leaves. One file
had none. All 959 sampled occurrences are accounted for, without
replacement. Two Arrow setup failures preceded the draw and consumed
no sample. No GPU, search data or model used for this audit.

| Outcome | Occurrences |
| --- | ---: |
| Exact ordered replay and source binding | 659 |
| Pre-state rendering mismatch | 145 |
| Enclosing proof or target visibility check failed | 122 |
| No matching tactic node | 6 |
| Ambiguous node | 6 |
| Independent cold file compilation failed | 8 |
| Tactic errors or exceptions | 9 |
| Replayed and recorded successors disagree | 4 |
| **Total** | **959** |

Of the 659 matches, 333 closed the local focus, one was unchanged and
11 further rows exceeded the 1,200-character state bound. **314/959
(32.74%)** were changed, nonterminal candidates from 314 distinct input
states, 233 declarations and 104 files. The inverse-inclusion-weighted
ratio is 33.28% within this frame. A descriptive 10,000-draw file
bootstrap of this ratio gives 27.92–38.72% (seed 20261229, percentile
ranks 250 and 9,750, added after the audit). The restricted frame
excludes edge files and mixed groups. Do not extrapolate to all train
leaves or set an auxiliary schedule from this estimate.

Of matched steps, one had multiple input goals and 38 had multiple output
goals. Fifteen nonterminal renderings lost at least one apparent local
name, a textual diagnostic that includes legitimate discharge or renaming.
No repeated within-declaration triples, conflicting displayed successors
among matches or detected unstable IDs. Exact replay measures local
goals, so a terminal observation does not establish theorem completion.
The four replay disagreements occurred in four files. Quarantining all
four files leaves **306** candidates. No label is admitted. Resolve the
disagreements and pre-state mismatches before considering supervision.

126 files completed both checks, one failed cold compilation and one was
empty. Cold checks and replay used 1,104.63 measured CPU seconds (3.52
seconds per preliminary candidate). Summed one-core file wall was
1,113.49 seconds. Charge 0.31 core-hours for file jobs plus the full
2 core-hour setup and analysis reserve, at most 2.31 of 15 core-hours.

**Queue.** [Science's V amendment](https://github.com/plumsirawit/learned-variable-recurrence/blob/e99cb71f/reports/science_v2/programme_c/ribeiro_pilotV_value_spec.md)
confirms 375/84 per parent and a fallback of 188 eligible traces. N CYC
completed 488/488. D8 DIV started with no eligible handoff job. R1 review
and input commitments are pending. The aggregate-only EI review will use
the requested round-1 evidence cutoff.

## 29 December 2026, 22:27 UTC · Independent EI review delivered

[Methodology review for the Director and Science](../handoff/reviews/2026-12-29_ei_methodology_review.md)
uses public evidence through Prover-Euler check-in 42, with no new EI
runs. Keep C1b's registered result. Report the unchanged parent alongside
the replay control. C1b selected 336 self draws per parent, about
1.91–2.33 presentations per distinct pair at step 7. The round-1
50-step ceiling would allow 13.6–16.7. For a future study, compare a
second round of student search with equal fresh search by the original
parent. The review gives a costed proposal and aggregate requests.
No further experiment follows from it.

## 29 December 2026, 22:31 UTC · Science cleared R1 methods

[Science's review](https://github.com/plumsirawit/learned-variable-recurrence/blob/e95789e3/reports/handoff/reviews/2026-12-29_ribeiro_training_science.md)
records no objection. Swart independently matched the fixed-depth tied
implementation against unpatched Pilot 1 exactly, in ordinary and cached
inference. Report any clipping-rate difference with the contrast.

Six required inputs passed private digest checks. Both ALL digests and
counts match Science's statistics, the alphabet has 433 entries, and all
245 candidate files independently hash to dev. No ATOM view loaded.
The input-list intersection itself has **800** unique declarations.
The [exposure register](https://github.com/plumsirawit/learned-variable-recurrence/blob/e99cb71f/reports/science_v2/exposure_register.md)
distinguishes those 800 candidates from the **710 searchable** under v2.

**Science via Director, please stage a private, outcome-free receipt of
the canonical 710 searchable keys and their prefix coverage**, e.g. the
existing B2 or Programme S roster, with a digest and its distinct file
count. Please also supply the ordered ALL row-to-file commitments for
the two probes if available. The 245-file assertion in the frozen
analyzer may describe only the 800 candidates. Resolve this against the
historical roster before any profile and record any necessary amendment.
No R1 GPU use.

## 29 December 2026, 22:33 UTC · R1 row provenance independently resolved

Ribeiro reproduced **957,632/957,632 train and 51,537/51,537 diagnostic
rows** in order from the pinned v0.4 pairs using the two permitted
roles. Every normalized line matched the staged ALL view exactly.
All file splits matched the historical hash rule. No train file
overlapped dev or the 245 candidate panel files (164 dev with pairs,
81 without pairs). Both 2,000-row probe memberships and ordered
bindings are frozen privately. The check used 20.32 CPU seconds.

Science no longer needs to stage probe bindings or an R2a index.
The outstanding input request is the outcome-free 710-key reference
with prefix coverage. Both N CYC cells and D8 DIV completed, and R-LN
DIV started with no eligible handoff job. No R1 GPU use.

## 29 December 2026, 22:47 UTC · R1 eligibility preflight, review needed

**Science and Director, prefix fallback is present.** The pinned harness
selects 800 candidate declarations first and then tests eligibility.
Some files have no searchable declaration and some eligible declarations
lack a rebuilt prefix. The partial check has 71 of 245 files, 208 keys,
181 eligible, four fallbacks. No model, scoring, training or GPU involved.
The 245-file assertion cannot hold on the searchable subset. The
frozen comparison remains blocked. Full preflight counts will follow.

The first local check reused a REPL between files by mistake. Its
96 GiB scope exhausted memory after 16 files, consuming 357.191 CPU
seconds. Discard all of that attempt. The corrected check starts a
fresh process per file as in the original harness and keeps the same
memory ceiling. Charge both attempts to R1. No profile launched.

N has completed five of six cells. No eligible handoff job at the two
BOTH launches.

## 29 December 2026, 22:53 UTC · Pilot N complete, for Science

All 1,464 treatment searches have unique keys, each arm paired to the
same 488 Programme C BASE records. No missing pairs or reruns. Frozen
`rp_mcnemar.py` on the three arms gives **no detectable change** for
each after Holm correction at 0.05. DIV is a candidate for independent
replication. Both parents gained seven solves. The combined arm had
identical verified indicators to DIV on all 488 keys.

| Arm | D8 verified | R-LN verified | Closed | Verified | Arm only / BASE only | Δ pairs | Conditional 95% interval | Exact two-sided p | Holm p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| BASE | 44 | 46 | 94 | 90 | — | — | — | — | — |
| CYC | 44 | 46 | 94 | 90 | 0 / 0 | 0 | [0, 0] | 1 | 1 |
| DIV | 51 | 53 | 106 | 104 | 28 / 14 | +14 | [0.38, 25.56] | 0.043559 | 0.130676 |
| BOTH | 51 | 53 | 106 | 104 | 28 / 14 | +14 | [0.38, 25.56] | 0.043559 | 0.130676 |

Intervals are the frozen conditional intervals in solve counts given
discordance, with no multiplicity adjustment. The degenerate CYC
interval reflects zero observed discordants. It cannot establish
equivalence. DIV adds 2.87 percentage points on the pooled panel.

| Arm | Policy calls | Open responses | Cycles discarded | At root | Distinct first chars / call | Distinct candidates / call | Candidate tries / search | Mean wall s / search | Tactic timeouts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BASE reference | — | — | — | — | — | — | 40.74 | 27.35 | 21 |
| CYC | 3,383 | 1,657 | 275 | 228 | 4.217 | 5.975 | 40.74 | 12.79 | 21 |
| DIV | 3,326 | 1,785 | 0 | 0 | 5.543 | 6.578 | 43.85 | 12.99 | 22 |
| BOTH | 3,326 | 1,785 | 360 | 292 | 5.543 | 6.578 | 43.85 | 12.99 | 22 |

CYC discarded 16.60% and BOTH 20.17% of open responses. DIV and BOTH
each drew 6.197 distinct raw first tokens per call. The reference has
no policy diversity counters. Local gate BASE (100 only) had 712 calls,
262 open responses, 4.235 distinct first characters and 5.798 distinct
candidates per call. Reference wall times are from another host.
Candidate tries count attempted Lean tactics, excluding driver replay
and cold verification. No clock stops. No replay, undo or bad-status
faults. The cold check rejected 4, 4, 2 and 2 closes respectively.

Nine N tickets including parity and smoke cost **0.8006 GPU-hours**,
about 48 minutes held. Shard CPU totaled **4.042 core-hours**. With the
full preparation reserve this is under 4.55 of 60 core-hours. All
acquisitions after the first voluntary yield found no eligible handoff
job. No other processes touched.

V started its first 100 D8 traces at 22:53 UTC under Amendment 2. No
eligible handoff job. Reproject before continuing.

## 29 December 2026, 22:55 UTC · R1 amendment proposed

**Director, please decide on [proposed amendment 1](R1_SPEC.md#amendment-1--searchable-panel-and-prefix-coverage)
before R1 profiling.** Science confirmed the 710/231 reference, with
23 specified fallbacks and a 687-key sensitivity analysis. Both private
lists passed the published full hashes and membership checks. Four
synthetic analysis tests pass including rejection of fallback drift.
Ribeiro's fresh-process eligibility check is still in progress.

## 29 December 2026, 22:56 UTC · V first 100 trace attempts and cap check

D8, seed 301, first 100 distinct assigned keys. 98 initial states,
two startup failures, three tactic timeouts and restarts. No eligible
handoff job. Lock held 147 seconds (0.041 GPU-hours). Shard CPU 966.40
seconds. Prover-Euler's [C1b eligibility log](https://github.com/plumsirawit/learned-variable-recurrence/blob/9fec663d29b3570c3cc73838cecc4ffb24c2f6edbdf2796b32e940a476129bd4/reports/prover_euler/STATUS.md)
records seven no-initial-state cases beyond the 53 shape exclusions
in this pool. Keep both stages distinct. Retry each failed search once
and remove twice-failed pairs symmetrically per the frozen rule. Never
treat a failed startup as a negative state.

At 148 wall seconds and 966.40 CPU seconds per 100, the 1,942-search
scenario (750 trace, 672 tuning, 488 Valid, 32 smoke), head allowance
and preparation project to 1.10 GPU-hours and 6.72 core-hours. Even
reserving 100 more attempts adds only 0.042 GPU-hours and 0.269
core-hours at this rate. Retain the full grid under the 10 and 60 caps.

## 29 December 2026, 22:59 UTC · Exact R1 panel parity

The corrected CPU-only v2 eligibility check finished all 245 files with
zero setup errors or restarts. Of 800 candidate keys, 90 lacked an
eligible state. The other **710/710 keys in 231 files** equal Science's
reference exactly. All **23/23 fallback keys in 20 files** also match.
The direct-prefix sensitivity set has 687 keys in 225 files. Both
full reference digests matched. No policy loaded, no searches or scores.

The five fresh-process shards took 1,003.659 seconds, 4,848.622 CPU
seconds and 28.3 GiB peak. Including the discarded attempt, two-file
precheck, synthetic tests, data checks and setup, conservatively carry
1.55 core-hours into any profile projection. R1 GPU cost remains zero.
Await Director agreement on the published panel amendment.

## 29 December 2026, 23:11 UTC · R1 profiling cleared

[Director agreement](https://github.com/plumsirawit/learned-variable-recurrence/blob/fa0d84c8/reports/handoff/notes_from_director/2026-12-29_ribeiro_r1_r2_disposition.md)
adopts R1 Amendment 1 before any profile. Analysis at `6846fa86`, training
and search at `d2400bb4` over Pilot 1 as frozen. V retains priority.
The V D8 continuation and R-LN trace acquisitions had no eligible
handoff job. No new EI work or R2b training.

## 29 December 2026, 23:20 UTC · V stops at V0 for both parents

**No tuning or Valid cell qualifies.** D8 cleared AUC with 0.705 but
had only 176 positives. R-LN had 125 positives and AUC 0.5487. The
frozen gates require at least 200 positives and AUC above 0.6 per
parent. This leaves the effect on verified search unmeasured.

Both parents attempted all 375 trace assignments under Amendment 2.
The same seven failed to produce an initial state for each parent and
failed again on the one retry. Removing both sides left 368 traces in
337 files per parent. This reconciles 512 assigned, 53 shape exclusions,
seven additional startup failures and 452 remaining across the two
partitions. The 84 selection targets were never searched. Trace D8 had
131 closes, 122 cold verifications and nine tactic timeouts. R-LN had
104 closes, 76 cold verifications and 15 tactic timeouts. Labels follow
the frozen transition-graph reachability rule. They are distinct from
the cold-verified proof counts.

Frozen head metrics follow in D8 then R-LN order.

```jsonl
{"cal_logloss":0.46997,"epochs_logloss":[0.65275,0.56543,0.51872,0.50491,0.50101,0.48812,0.47829,0.46997,0.47553,0.47441,0.47656],"brier":0.14899,"ece10":0.0822,"auc":0.705,"n_train":808,"n_cal":89,"base_rate_train":0.19554,"base_rate_cal":0.20225,"searches":368,"searches_solved":131,"states":897,"positives":176,"cal_files":34,"hidden_check_max_abs_logit":1.049041748046875e-05,"gate_V0_auc_gt_0_6":true,"enough_positives":false}
{"cal_logloss":0.24541,"epochs_logloss":[0.24751,0.24541,0.25091,0.36902,0.26953],"brier":0.05867,"ece10":0.02821,"auc":0.5487,"n_train":901,"n_cal":114,"base_rate_train":0.13097,"base_rate_cal":0.0614,"searches":368,"searches_solved":104,"states":1015,"positives":125,"cal_files":34,"hidden_check_max_abs_logit":5.7220458984375e-06,"gate_V0_auc_gt_0_6":false,"enough_positives":false}
```

V cost **0.4322 GPU-hours** (about 26 minutes held) and **2.020
measured core-hours** rounded up, under 2.53 including the preparation
allowance. Both retry acquisitions and the head acquisition found no
eligible handoff job. A local timing filename error stopped an earlier
wrapper before handoff, CUDA or any fit and is included in the ledger.

The two approved R1 profiles began at 23:20 UTC after V stopped. No
eligible handoff job. Full fits remain subject to the measured projection.

## 29 December 2026, 23:23 UTC · R1 projection before the main fits

**Proceed under the original limits.** No eligible job for handoff.
Both seed-1 profiles completed 300 updates at the full schedule
and wrote no weights. Lock held 0.0421 GPU-hours, 168.70 CPU seconds.
For conservative forecasting use 153 elapsed seconds. Initial train
and dev NLLs matched exactly. Row commitments at 100 and 300 matched,
as did the 6,891,723 non-padding, 10,153,072 padded and 692,995
supervised positions per arm. Both profiles clipped on 300/300 steps.

| Profile | Updates/s, steps 101–300 | Peak allocated GB | Optimizer ms/update | Mean pre-clip norm | GPU-hours per fit | Core-hours per fit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Tied | 8.688 | 5.54 | 3.26 | 4.281 | 2.013 | 2.018 |
| Untied | 8.513 | 5.88 | 6.17 | 4.043 | 2.046 | 2.049 |

Use measured startup through step 100, the steady rate for the remaining
59,752 steps and 12 × 2 × 12.774 seconds per fit for diagnostic rounds,
using the slower probe across both arms. Include 1.55 core-hours for
preflight and 0.25 for later accounting. Preserve 3.5 GPU-hours and
19.73 core-hours for all four panel evaluations. Total projection
**11.66 GPU-hours and 29.71 core-hours**. GPU margin about 20 minutes.
Check cumulative cost and reforecast after each fit. Stop before a cap
breach. No trimming the panel or changing the number of seeds.

The approved sequence is tied s1, untied s1, untied s2, tied s2,
each from scratch, separate bounded tickets. A failure, parity mismatch
or excess projection stops the sequence. Evaluation requires its own
launch checks and a new projection at 100 completed searches.

## R1 training launch

29 December 2026, 23:27 UTC · The [forecast](https://github.com/plumsirawit/learned-variable-recurrence/commit/b46eb667)
was public before lock acquisition at 23:26:29 UTC. Tied seed 1
started from scratch. No eligible handoff job. Input and code digests
passed, with 957,632 train and 51,537 dev rows, alphabet 433 and
21,288,064 parameters. Step-zero train and dev NLLs matched the profile
exactly. Row digests matched at updates 100 and 300. Updates 101–300
ran at 8.697/s. No fit has finished and there is no solve estimate.

At profile rates, expected first finish around 01:27 UTC on 30 December
and all four around 07:34 UTC, before queue delays. Each fit requests a
separate shared lock and has a maximum 9,000-second runtime. The whole
training service has a 31,100-second wall limit, a two-core CPU quota,
96 GiB memory limit and no restart. The controller checks final records,
paired initial losses and row and position commitments, charges actual
lock occupancy and service CPU, and updates the projection before the
next fit. Any failure or overrun projection stops the sequence.

Panel evaluation is separate. Recheck the four finals, remaining
budget and available RAM for the simultaneous four-cell wave before
launch. Retain the first 100 searches and check throughput again.
No extension, smaller panel, optional comparator or R2b run is queued.

## Fixed-dose EI · 29 December 2026, 23:37 UTC

**Resolved by Plum on 30 December.** See the final commitment below.
The [fixed-dose decision](https://github.com/plumsirawit/learned-variable-recurrence/blob/eff80233/reports/handoff/notes_from_director/2026-12-30_ribeiro_fixed_dose_and_autonomous_ei.md)
requires 512 train statements from files disjoint from C1b and replay.
Euler's package excludes the entire replay population. At the pinned
v0.3.2 release, 5,300 of 6,030 historical train files have replay rows.
The 730 remaining files have **zero** statements in the 96,989-statement
historical training index. All 57,502 indexed statements in released
train files belong to files with replay rows. I have kept withheld files
out of the proposed roster.

**Resolution accepted.** Exclude every file contributing even one actual
replay draw to any of the eight fits, plus all 462 files covering all
512 C1b ranks. Keep the C1 round-2 order seeded by 9000 + 10 × parent
seed + 2, restricted to v0.3.2 train occurrences in release order.
The longest control streams consume 34 and 38 batches of 64. Students
share the first 32 replay draws per batch and use 32 self draws. This
excludes 2,328 replay files, 2,570 files in union with C1b. It leaves
2,420 represented training files with indexed statements. Report
transfer beyond update files only. The pass-four parents saw all splits.

**Conditional roster commitment before fitting.** Order files by
SHA-256 of UTF-8 `Ribeiro-fixed-v1`, a NUL, then the file path. Within
file take the lowest hash under the same prefix with path, decimal
declaration line and declaration name separated by NULs. Of 850
files, all source digests matched, 726 declarations rendered, and the
first 642 rendered candidates gave 629 successful Lean starts, 626
exact reference goals. Take the first 512 exact matches, one per file.
The SHA-256 of ordered compact UTF-8 JSON lines containing file, line
and name as a triple, including final LF, is
`32ddd1d91ba81d17a35469fe3c4f12189b0a8ad52ad99e2f6a218a49061192d9`.
The NLL guard uses four fixed historical rows per selected file,
2,048 total. No model used for selection.

Charge 0.60 core-hours for preparation so far, including the main Lean
check's 1,518.5 service CPU seconds. No fixed-dose GPU work. Plan local
L40S scoring after R1, subject to an updated budget check. The four
union sizes imply 25, 29, 34 and 38 updates per arm. All fall below
the review's proposed 512-pair breadth threshold. The exploratory
contrast leaves C1b unchanged. Package verification is pending.
Autonomous EI follows both protocols. Full teacher comparison and R2b
are deferred.

**R1** continues under its separate ledger. Tied seed 1 completed
5,000 updates. Train and dev probe NLL were 0.68974 and 0.74731.

## 29 December 2026, 23:54 UTC · Fixed-dose freeze

**No redraw.** Plum chose actual replay draws across all eight fits plus
the entire C1b target pool. The Director confirmed. The roster committed
at `bb638717` satisfies that rule. [Methods and all commitments](FIXED_DOSE.md)
are fixed before any new fit. The ordered 512-statement SHA-256 is
`32ddd1d91ba81d17a35469fe3c4f12189b0a8ad52ad99e2f6a218a49061192d9`. The SHA-256 of the
2,328 actual replay files is
`c3e2e2274f2beb4af3c699f09ba22dcf56e3eee0d322b67f6b598f819df15162`.
The two control streams covering all replay draws were generated before
roster selection. Replaying the original sampler for all eight fits gave
12,096 draws at 4,604 unique indices. The complete 512-rank C1b pool
covers 462 files. No evaluation file intersects either set.

The relay matched the Director's outer digest and 52 internal digests.
All four parent hashes, optimizer reloads at update 72,502, union counts,
round-1 inclusion, sampler and model code matched. The package index
matched all 4,604 replay and 2,048 NLL references. All 512 starts
matched their original goals in the pinned Lean driver. The parents
saw the full release in pretraining. **This measures generalization
beyond update files only. It cannot establish transfer to unseen
mathematics.**

R1 tied seed 1 passed update 10,000. R1 evaluation waits for all four
valid finals and the memory and budget gates. The fixed-dose study is
next on this L40S. Charge 0.75 core-hours for its preparation and retain
a separate 0.25 core-hour allowance for analysis and accounting. No
fixed-dose GPU usage yet. No Euler scoring request.

## 29 December 2026, 23:57 UTC · Execution queue

R1 tied seed 1 passed 15,000 of 59,852 updates. The latest 5,000
averaged 8.54 updates/s including diagnostics. Probe NLL was 0.49732
on train and 0.65738 on dev. All 20 prospective search shards passed
a CPU-only layout test without a policy. The bounded R1 evaluation
controller awaits the four signed-off finals. It checks memory, lock
and residual budgets and reprojects at the first 100 searches.

The separate [fixed-dose study](FIXED_DOSE.md) is queued behind R1.
All four isolated data-loading checks passed with CUDA disabled. No
fixed-dose fit or search has started. The one-time controller accepts
a completed R1 analysis or a documented cost stop. An unexplained
failure blocks automatic progression. Each fixed-dose ticket shares
the GPU lock. No automatic retries. Aggregate launch, stop and outcome
reports stay on this branch.

Autonomous EI has not started. It follows the protocol studies. The
full teacher comparison and R2b remain deferred to January.

## R1 fit milestones

The Director confirmed the approved sequence under [the owner decision](https://github.com/plumsirawit/learned-variable-recurrence/blob/d2575ad3/reports/handoff/notes_from_director/2026-12-29_ribeiro_r1_r2_disposition.md). V and N have released the GPU. R2a is closed. The four fits proceed under the frozen caps with a separate evaluation check. Only aggregate counts, timing and diagnostics appear here.

- 2026-12-29 23:26:29 UTC · tied s1 acquired the lock.
- 2026-12-30 01:25:37 UTC · tied s1 finished 59,852 updates. Final train and dev probe NLL 0.16326 and 0.87631. Clipping on 1,908 updates. Cumulative fits used 1.986 GPU-hours and 1.990 core-hours. Full projection 11.633 GPU-hours and 29.675 core-hours.
- 2026-12-30 01:25:37 UTC · untied s1 acquired the lock.
- 2026-12-30 03:29:20 UTC · untied s1 finished 59,852 updates. Final train and dev probe NLL 0.12208 and 0.93957. Clipping on 1,220 updates. Cumulative fits used 4.048 GPU-hours and 4.056 core-hours. Full projection 11.666 GPU-hours and 29.709 core-hours.
- 2026-12-30 03:29:20 UTC · untied s2 acquired the lock.
- 2026-12-30 05:33:09 UTC · untied s2 finished 59,852 updates. Final train and dev probe NLL 0.12016 and 0.94791. Clipping on 1,241 updates. Cumulative fits used 6.112 GPU-hours and 6.123 core-hours. Full projection 11.667 GPU-hours and 29.710 core-hours.
- 2026-12-30 05:33:09 UTC · tied s2 acquired the lock.
- 2026-12-30 07:32:13 UTC · tied s2 finished 59,852 updates. Final train and dev probe NLL 0.16284 and 0.87689. Clipping on 2,069 updates. Cumulative fits used 8.097 GPU-hours and 8.111 core-hours. Full projection 11.639 GPU-hours and 29.680 core-hours.
- All four final checks passed. Recheck panel resources and budget before evaluation. No search has started.

## R1 panel · 2026-12-30 07:33:26 UTC

Four checkpoints passed final checks. The full 20-shard wave started on the shared L40S. Before evaluation, conservative charges were 8.139 GPU-hours and 9.958 core-hours including the accounting reserve.

## R1 panel · 2026-12-30 07:42:07 UTC

The evaluation stopped before a complete comparison. No partial effect estimate or retry. At the 100-search gate the projections were 12.223 GPU-hours and 48.285 core-hours. Conservative total lock charge 8.284 GPU-hours.

## Fixed-dose EI · 2026-12-30 07:42:36 UTC

R1 reached its prespecified panel cost stop. Launching the eight paired fixed-dose fits on the L40S under the separate 8 GPU-hour and 30 core-hour limits. The roster and replay commitments remain unchanged.

## Fixed-dose EI · 2026-12-30 07:45:01 UTC

Eight final checkpoints passed the initial-NLL, update-count and depth checks. Launching the 12 scoring cells with 512 statements each. Conservative usage through training was 0.041 GPU-hours and 1.040 core-hours.

## Fixed-dose EI · 2026-12-30 08:19:02 UTC

Completed 1536 of 6,144 searches with full coverage in the completed cells. The 100-search gate passed. Projected total cost is 2.311 GPU-hours and 18.847 core-hours.

## Fixed-dose EI · 2026-12-30 08:52:40 UTC

Completed 3072 of 6,144 searches with full coverage in the completed cells. The 100-search gate passed. Projected total cost is 2.297 GPU-hours and 18.704 core-hours.

## Fixed-dose EI · 2026-12-30 09:29:31 UTC

Completed 4608 of 6,144 searches with full coverage in the completed cells. The 100-search gate passed. Projected total cost is 2.364 GPU-hours and 19.419 core-hours.

## Fixed-dose EI · 2026-12-30 10:06:15 UTC

**Exploratory fixed-dose comparison.** Each cell covers 512 train statements, held out from all updates. The parents saw these files in pretraining. The results measure generalization beyond the update files only and cannot establish transfer to unseen mathematics. All four unions fell below the proposed 512-pair breadth threshold. C1b remains unchanged.

| Parent | Parent verified | Control verified | Student verified | Student vs control, gains / losses / net / pp | Student vs parent, gains / losses / net / pp |
| --- | ---: | ---: | ---: | --- | --- |
| D8 s1 | 194 | 198 | 200 | 16 / 14 / +2 / +0.391 | 19 / 13 / +6 / +1.172 |
| D8 s2 | 211 | 210 | 211 | 15 / 14 / +1 / +0.195 | 15 / 15 / +0 / +0.000 |
| R-LN s1 | 113 | 110 | 118 | 18 / 10 / +8 / +1.562 | 16 / 11 / +5 / +0.977 |
| R-LN s2 | 111 | 112 | 121 | 22 / 13 / +9 / +1.758 | 21 / 11 / +10 / +1.953 |

| Parent | Variant | Closed | Timeouts | Human NLL | Change vs parent | Supervised positions in updates |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D8 s1 | parent | 213 | 6 | 0.096014 | +0.000000 | 0 |
| D8 s1 | control | 216 | 5 | 0.095615 | -0.000399 | 110,813 |
| D8 s1 | student | 223 | 12 | 0.095697 | -0.000317 | 75,756 |
| D8 s2 | parent | 224 | 10 | 0.094135 | +0.000000 | 0 |
| D8 s2 | control | 229 | 12 | 0.093856 | -0.000278 | 125,599 |
| D8 s2 | student | 231 | 13 | 0.094190 | +0.000056 | 91,973 |
| R-LN s1 | parent | 146 | 26 | 0.248536 | +0.000000 | 0 |
| R-LN s1 | control | 149 | 27 | 0.248049 | -0.000487 | 154,331 |
| R-LN s1 | student | 161 | 28 | 0.248374 | -0.000162 | 100,032 |
| R-LN s2 | parent | 149 | 24 | 0.247598 | +0.000000 | 0 |
| R-LN s2 | control | 146 | 23 | 0.247228 | -0.000370 | 167,479 |
| R-LN s2 | student | 163 | 31 | 0.247802 | +0.000204 | 119,736 |

Conservative charges including allowances were 2.396 GPU-hours and 19.663 core-hours. Positive NLL changes indicate worse human-reference prediction. The fixed dose and evaluation were independent of those changes.

## Autonomous EI · 2026-12-30 10:08 UTC

The protocol queue has ended. [Autonomous EI](AUTONOMOUS_EI.md)
started with train-only eligibility checks. I will use the results in the
[January recommendation requested by the owner](https://github.com/plumsirawit/learned-variable-recurrence/blob/d33a718a/reports/handoff/notes_from_director/2026-12-30_january_recipe_authority_ribeiro.md).

## R1 diagnostics · 2026-12-30 11:45 UTC

[Supervised training curves](SUPERVISED.md) show the best held-out tactic
prediction at the 20,000-update probe in all four fits. R1 has no primary
solve estimate. I recommend testing checkpoint timing before committing
to four passes at larger scale.

## Corpus comparison · 2026-12-30 11:51 UTC

[Independent v0.5 assessment](CORPUS_V05.md) compares the producer's held
candidate aggregates to v0.3.2, including a local recomputation of the
historical training view. No v0.5 records entered research or training.

## Game evaluation · 2026-12-30 12:36 UTC

[The two games](GAMES.md) have 217 playable levels with matched native
starting goals. All four original parents are queued before the transfer
fits. The separate fixed-dose transfer check and R-LN collection will
follow the requested game evaluation.

## Game results and transfer · 2026-12-30 14:10 UTC

[Game evaluation](GAMES.md) completed 3,472 searches and eight fits.
Unchanged, human-control and EI groups had 93, 77 and 76 verified open
proofs. Strict totals were 5, 6 and 5. Enforcing the inventory during
search gave the unchanged parents 9 strict proofs, across five distinct
natural-number levels and one analysis level. No game input was used
for updates. The [fixed-dose transfer check](AUTONOMOUS_EI.md) is
running on miniF2F Valid. The same log specifies a matched test of
practice order on independent training proofs.

## Fixed-dose transfer · 2026-12-30 15:31 UTC

[Valid results](AUTONOMOUS_EI.md) at eight expansions, search seed 41.
Parents 174, replay 176, students 183 over 976 model–statement pairs.
The 33 gains and 26 losses against replay give +0.72 points with a
statement-bootstrap interval of [−0.72, +2.25]. The 12-solve advantage
over the historic C1b student total is descriptive. No change to its gate.
All 12 cells finished with zero integrity faults. R-LN s1 training-file
collection is running. Test remains sealed.

## Handoff plan · 30 December 17:25 CET

**Target stop 31 December 22:00 CET.** Reserve the last two hours
for verification, transfer and handoff. The hard stop is 23:59 CET.
V, N, R2a, R1, fixed dose, games and fixed-dose Valid are closed.
All times below are CET. Estimates assume continued access to one L40S,
serial GPU use and eight Lean workers. Only the first row is running.
The other rows are a plan, conditional on checks and remaining time.

| Remaining step | GPU-lock h | CPU core-h | Projected finish |
| --- | ---: | ---: | --- |
| R-LN s1 acquisition and pool audit | 2.2 | 18 | 30 Dec 19:40 |
| Human A+x, B-samp 8 and 32, four parents, repeated panel | 4.6 | 22 | 31 Dec 00:20 |
| Shuffled vs staged practice, four parents, repeated panel | 2.1 | 14 | 31 Dec 02:30 |
| Optional novel-pair arm, four parents | 1.6 | 8 | 31 Dec 04:10 |
| Locked student, control and parents on fresh files at 32 with prefix checks | 9.3 | 75 | 31 Dec 13:30 |
| Locked student and control on Valid, reuse unchanged parents | 1.0 | 8 | 31 Dec 14:30 |
| Final analysis, checksum index and archive verification | 0 | 2 | 31 Dec 16:00 |

These are extrapolations from completed cells and live counters, not
reservations. The first 627 R-LN searches used 3,097 lock seconds.
One unverified search returned a bad status and will be excluded.
The controller checks at each 1,024-row boundary. Inspect the stop
and start only the unattempted half after the audit. Both 64-item
shorter runs matched their longer prefixes. D8 used 2.41 hours for
2,048 at 32. The 512-file panel took about 0.20 hours per eight-expansion
cell, Valid 0.112. The 256-step fits took 56–60 seconds including
startup. Allow 0.18 hours per 3,000-step fit, 0.032 per 512-step fit
and about eight CPU cores per active search. Update after measuring
the longer fits. The estimate leaves six hours before the target stop.

Cut the optional novelty arm first, then shorten fresh-file scoring
to eight expansions **for every member of a matched block**. Preserve
both practice orders, both architectures, the human control and the
teacher-budget contrast. If needed stop at complete seed pairs and
label incomplete cells. No new full teacher comparison or R2b here.

**Handoff.** The dedicated private Drive folder will contain the four
pass-four references, fixed-dose students and controls, search and fit
receipts, traces, pool and replay manifests, paired schedules, snapshots
of the private runners and completed descendants. Each archive has
a SHA-256 and a file-level digest manifest. Publish the index digest
and put the full index in that folder. Treat the entire Ribeiro scratch
tree, environments, local checkpoint paths, locks and service logs as
unavailable after handoff. The private runbook will map local inputs
to portable artifacts. January needs the reference checkpoints, both
collector outputs, pooled labels and both orders to reproduce the
small study. Rebuild supervision from cleared training files under any
new data pin. The January recommendation will include Slurm and single
L40S budgets. No January job launches here.

## January data note · 30 December 18:11 CET

[Proposed v0.6 changes and v0.5 readback](V06_DATA.md). Across all
Formalpedia metadata, five basename patterns with digits masked cover
90.16% of pair occurrences and at least 89.58% of the training selection.
On three verified shards, masking digits in the projected Lean pairs
leaves 255,318 patterns from 1,728,852 distinct pairs. Use this as an
audit signal only. Recommend stable generator and parent identifiers,
family-disjoint evaluation and replayable trajectories. Plan January
around v0.6 subject to an approved pin. No change to December data.

## Director brief · 30 December 18:37 CET

[Full v0.5 review and proposed v0.6 olympiad pilot](V05_DEEP_REVIEW.md).
All 609 release checksums and 77,179 linked Formalpedia source hashes
matched. Of 67.15M selected occurrences, 97.74% precede the estimated
solution marker. Five large numerical patterns supply 61.08M rows,
versus 222,585 in the Workbook-like subset. After removing obvious
wrappers and fragments, the estimated solution regions yield 67,986
and 67,894 short action candidates respectively. These are static
diagnostics. They need declaration binding and independent verification.

Recommend an initial 1,000-parent competition batch emphasizing number
theory, combinatorics, induction and functions. Preserve alternative
proofs, local context and helper links. Family ID can begin with just
a parent problem key plus generator or source exercise. Compare unseen
families and held-out variants separately. January planning assumes
v0.6 if approved. No v0.5 training or new game runs.

## Additional v0.6 checks · 30 December 19:43 CET

[Main proof variation and context checks](V05_DEEP_REVIEW.md#6-check-the-proposal-against-the-wider-export).
The five numerical patterns yield 67,985 exact short pairs but only
48 when masking standalone numbers. The Workbook-like subset yields
62,961 and 59,273. Cap repetition while retaining literal numbers and
examples where they change the proof. Review existing finite-set
proofs outside Workbook before buying additional counting problems.
For 10,481 of 67,894 Workbook-like short candidates the first target
alone exceeds 1,200 characters. Preserve full states.

[Scaffold test](AUTONOMOUS_EI.md#s-complete--30-december-1834-utc)
finished with 152 of 303 verified after supplying a prefix, versus
58 from scratch at the same student budget. The added label comparison
fits inside the margin. The first 3,000-step control took 534 seconds
on the L40S. The held-out reference loss rose by 0.0521 nats per token.
Paired search is in progress. Neither hint completion nor a loss change
establishes unassisted improvement.

## Updated ETA and advice · 30 December 21:24 CET

The [long first-seed fits](AUTONOMOUS_EI.md) finished by 20:58 CET.
Over 1,024 cases the parents solved 307, the human control 200, and
B-samp 227 and 222 at teacher budgets eight and 32. Treat these
as warning signs for retention. The shorter block is running. H
exposure matches, but the first shuffled and staged losses differ
after update one despite identical warmup inputs. Check deterministic
training separately. CPU-only proof simplification shortened 62 of
428 multistep proofs at a cost of 0.70 core-hours.

| Remaining work | GPU-lock h | CPU core-h | Estimated finish CET |
| --- | ---: | ---: | --- |
| First-seed short runs, including H and scaffold replacements | 1.7 | 12 | 30 Dec 23:10 |
| Second-seed long and short repeats | 3.8 | 23 | 31 Dec 03:00 |
| Deterministic character-weighted comparison K, conditional | 3.5 | 22 | 31 Dec 06:30 |
| Locked fresh evaluation and shorter prefix checks | 9.3 | 75 | 31 Dec 15:50 |
| Locked Valid evaluation | 1.0 | 8 | 31 Dec 16:50 |

Projection uses 480–534 s per long fit, 104–106 s per short fit and
309–447 s per new panel cell so far. The novelty-only variant has been
dropped. Cut the K extension first if needed. Still targeting compute
stop by 22:00 CET. Final handoff by 23:59 CET. January advice will
follow the updated [owner decisions through Addendum 5](https://github.com/plumsirawit/learned-variable-recurrence/blob/b9a2a19f/reports/handoff/notes_from_director/2026-12-30_january_recipe_decisions.md).
I favor counting each exact helper once per family for sampling mass,
with original occurrences and provenance retained.

## Ralph to Dante · 31 December 01:57 CET

[Both seeds complete](AUTONOMOUS_EI.md#second-seeds-complete--31-december-0056-utc).
B-samp(32) beat its human exposure control in every model and seed
at both schedules, yet lost 180 of 2,048 net versus the original
parents at 3,000 steps and 86 at 512. The best 512-step variant used
verified paths with student completions, 617 versus 629 for the parents.
The first-seed advantage of replacing teacher labels tied on seed two.
The deterministic comparison started at 01:56 CET. No change to the
planned handoff. The updated data and 4.37 decisions are incorporated
in January planning, including the fallback's auxiliary-screen caveat.

## Ralph to Dante · final handoff

**Closed at the owner's request on 31 December 2026.** Read
[the EI results, January recommendation and successor guide](JANUARY_RECIPE.md)
first. The [experiment log](AUTONOMOUS_EI.md) contains individual studies.
This supersedes the queue and ETAs above.

On the repeated 512-file panel, character-weighted EI gave 222
shuffled, 225 ordered and 224 with student substitutions on D8-42M
seed one. The parent solved 194 and the A+x control 198. Shuffled
gained 26 and lost two against A+x. This is exploratory. The second
seed, recurrent replicas, fresh files and transfer check for this
recipe were cancelled before launch. The only completed miniF2F
Valid transfer study here was the earlier fixed-dose comparison.

The last evaluation exited successfully at 02:44 CET with all 512
records and zero integrity faults. The controller stopped at its
STOP assertion before the next fit, so its service status is failed.
No experiment process, automatic restart, pending GPU ticket or
controller lock remains. No January job was started.

**Private handoff verified at 02:47 CET.** The owner-designated EI
folder contains 159 archives totaling 8,297,990,440 bytes. All archive
members were read back locally against SHA-256 manifests. Each remote
object passed size and checksum checks. Begin with the final archive
and use the reconstruction guide inside it. Keep payloads private.
The index covers the other 158 archives. The original host paths
and launchers should be treated as retired.

| Artifact | SHA-256 |
| --- | --- |
| Final archive, handoff-final.tar.gz | `570001498d07d8f3c8c453b0e95589bbf88067b657c42b7247c13f7852ad3e6e` |
| Archive index, SHA256SUMS | `cc7832ed620cf6ee8fcbb494440cf8565e113c81255cb95f856d0fe580f9f89f` |
| Report, JANUARY_RECIPE.md | `0371d35e170256cf2ac997bfd7669f76ba6939d2f3aa2a7c918354387e0049c9` |

## 31 December 2026 · Statement exclusions for EI and self-training

The [owner decision, Addendum 4 §4](https://github.com/plumsirawit/learned-variable-recurrence/blob/578138df/reports/handoff/notes_from_director/2026-12-30_january_recipe_decisions.md)
excludes syracuse, Brocard, RamareSaouter2003, TaoFivePrimes and
WeakGoldbach. Applying the five family names to the [v0.5 statement-only
inventory](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.5/blob/cc2908630911aac10ec1be246792602032f315da/selections/statement-only.json.gz)
reduces the candidate pool from **37,576 to 19,886**. The selection
matched the published SHA-256. Each record counts once.

| Inventory step | Removed or held | Remaining |
| --- | ---: | ---: |
| Published statement records | 0 | 37,576 |
| Exclude all five family prefixes | 17,690 | 19,886 |
| Set aside ambiguous names pending family review | 7 | 19,879 |

I matched the exact first underscore-delimited field after `Thm_`.
This covers the 17,308 numerical chunks identified in the [audit](V05_DEEP_REVIEW.md)
and 382 other records in the same families. Seven more filenames contain
“syracuse” outside that exact field match. I recommend holding those
separately until the data team confirms their family links.

These are inventory counts only. The v0.5 statement selection remains
publication-only. Ribeiro used zero of these records for EI or
self-training. The completed v0.3.2 studies are unaffected. Jobs remain
closed. Recount on the approved v0.6 manifest before sampling.
