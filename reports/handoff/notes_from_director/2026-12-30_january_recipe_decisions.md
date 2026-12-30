# January 2027 recipe: owner decisions so far (30 Dec 2026)

**From:** Director, recording Plum's decisions from 30 Dec. This note records decisions, not a finished recipe. Plum will amend it as the depth ablation and Ribeiro's recommendation come in.

## Deliverable and timeline

- **Model deliverable deadline: 15 Jan 2027, 23:59 CET.**
- **Indicative timeline:**

| Dates | Step |
|---|---|
| 31 Dec – 3 Jan | Data work |
| **3 Jan 23:59 CET** | Data freeze: v0.6 if ready, otherwise v0.5.1 |
| 1–3 Jan, in parallel | Training code, smokes and throughput |
| 4–12 Jan | Pretraining, 8 days |
| 12–15 Jan | Posttraining and evaluation |

## Pretraining (decided)

- **Base models:** **R-LN-inj-100M, D-100M (equal parameters) and D-650M** (equal FLOPs, assuming r̄ = 12). **D-1.95B is dropped.** Two seeds each, six runs.
- **Revisions from the depth ablation:** r̄ and the size of the equal-FLOP dense model may change with its results. The rule is dense ≈ R × (2 + 2r̄)/4. The ablation also shows which equal-FLOP dense form is stronger: more parameters (D8) or longer training (D4-60k).
- **Loss:** unchanged. The loss covers tactic characters plus EOS only, with **no loss on goal text**. The data gap against Chinchilla is closed with more data (v0.6), not with a change to the loss.
- **Checkpoints:** keep the last 3 checkpoints of every run and evaluate their average. Select checkpoints by verified dev search (miniF2F Valid or the dev panel), applied identically to every arm.
- **Compute:** 16 instances of the D-MATH ISG node type "2x NVIDIA RTX 4090 with 24 GB VRAM", reserved through Slurm for 8 days of pretraining. Plum is confirming the reservation details.
- **Sampling:** source-balanced sampling (Ribeiro's CORPUS_V05 recommendation). Details go into the pretraining spec.

## Data (decided)

- **v0.6 acquisition is authorized,** with the data freeze on 3 Jan 23:59 CET. v0.5.1 (attempt 4 confirmed, fe5c2ea3) stays the first priority.
- **The `gdrive:proto-lean-corpus/` contents go to FormalMath.** FormalMath inventories them first. FormalMath then decides how much of them to use, and how, for v0.6.
- **Finer atomic steps** (LeanTree / NanoProof style) are recommended for v0.6 as an additional view:
  - split `calc` into `have` steps plus a final `exact`;
  - split multi-rule `rw` into single rewrites;
  - put `cases` and `induction` branches in separate steps;
  - mask nested `by` blocks as child goals.
  - This extends Pilot 1's atomic view (ATOM-4p +1.9 points).
- **NuminaMath-LEAN is approved as a candidate source,** subject to licence review and a contamination judgement by FormalMath against miniF2F (both splits), PutnamBench and the 710-theorem dev panel. FormalMath keeps whatever passes.
- **Out of scope for now:** natural-language pretraining.

## Small ablations, queued on Prover-Euler after the depth ablation

Science specifies each one before any data exists. All run at 5M.

| Ablation | Cap |
|---|---|
| Goal-text loss (Plum's hypothesis test; it does not change the January loss) | ≤ 10 GPU-h |
| Random renaming of hypotheses and goals, plus hypothesis shuffling. Names may carry real signal for reasoning, so this is decided only after the result. | ≤ 10 GPU-h |
| Muon (matrices) + AdamW (embeddings) and the warmdown schedule, against our AdamW + cosine | ≤ 15 GPU-h |

## Posttraining (pending Ribeiro)

Plum discusses posttraining with Ribeiro directly. Recommendations are sent to Ribeiro for its January plan:

| Item | Plum's position |
|---|---|
| Adaptive curriculum: down-weight always-solved, never-solved and one-tactic-solved theorems (NanoProof matchmaker) | Strong yes |
| Proof simplification before replay | Follow NanoProof's precedent unless Ribeiro advises otherwise |
| 10% supervised data in every RL batch | Ribeiro to recommend |

**V64 pilot (queued):** a value function as 64 bin tokens in the same model's vocabulary, instead of a separate head. If it fails, the value function is dropped by default.

Posttraining compute is decided later, possibly on smaller GPUs if queues are long.

## Not adopted

- AND-OR MCTS search.
- Scaling to NanoProof's 1B size.

## Addendum 1: pretraining compute (30 Dec 2026, Plum)

**Access.** Plum holds approved D-MATH shareholder access on Euler, share `ls_math`, sponsored by Prof. Iozzi. This is not an exclusive reservation: the share is shared with other D-MATH users. Per `my_share_info` and the ISG guide (18 June 2026), the share holds:

- **1,216 cores, 4,160 GiB RAM and 72 GPUs.**
- **28 nodes with 2× RTX 4090 (24 GB) each, 56 GPUs in total.** Each of these nodes has 16 cores and 48 GB RAM.
- **16 nodes with 1× RTX Pro 6000 Blackwell (96 GB) each.** Each has 8 cores and 96 GB.

Submit with `-A ls_math`. Slurm shows no per-user GPU limit on our associations.

**Working limit for January pretraining:** **8 nodes × 2 RTX 4090 = 16 GPUs**, for 8 days (4–12 Jan). That is about 29% of the share's 4090s. If the queue makes 16 GPUs impractical, Plum may raise the limit, at the cost of a longer queue.

- **Budget check.** 16 GPUs × 192 h ≈ 3,070 GPU-h. The six runs need about 1,060 4090-GPU-h per pass at r̄ = 12 (estimated, about 40% MFU), so about 2 passes fit with margin. Throughput is to be measured.
- **Engineering notes for Prover-Euler:**
  - Use whole-node jobs (2 GPUs, 16 cores, 48 GB) with DDP.
  - Multi-node DDP is needed only if a run must exceed one node's throughput. Measure the interconnect cost first.
  - Partition time limits require checkpoint and resume chaining. gpuhe.120h allows 5 days, and `.bulk` partitions allow longer.
  - Each GPU gets about 24 GB of host RAM, so stream data rather than loading it whole.

The RTX Pro 6000 nodes (96 GB) are an option for posttraining or for the 650M runs if the 4090 queue is long. Keep one precision per experiment.

## Addendum 2: atomic-step view is the January pretraining view (30 Dec 2026, Plum)

**Evidence.** Pilot 1 at 21M on Mathlib, dev panel of 710, two seeds (Science 59cf0e92):
- the atomic-step view (ATOM-4p) beats the all-pairs view trained identically (ALL-0.3U) by **+1.69 points in each seed** (p 0.018);
- shorter training alone adds nothing (ALL-0.3U − ALL +0.2 points, p 0.85).

**Decision (Plum).** January pretraining uses the atomic-step view. Datasets that don't yet support it gain it now:

| Release | Contents |
|---|---|
| **v0.5.2** | v0.5.1 plus an atomic-step view for every source where one can be derived. It becomes the fallback dataset if v0.6 misses the 3 Jan freeze. |
| **v0.6** | Built with the atomic-step view from the start. |

**Definition.** Use **Pilot 1's ATOM rule**, the tested definition:
- leaf tactic steps;
- container heads for `have` / `haveI` / `suffices` / `obtain … :` / `replace`, emitted at the container's goals-before;
- `·` and `classical` dropped;
- `calc` kept whole if it is ≤ 192 characters;
- other containers dropped and counted.

The reference implementation is `scripts/lp_views.py` at main `6b92524b`. Science answers any questions on the definition.

**Finer LeanTree / NanoProof splits.** These split `calc` into `have` steps, split multi-rule `rw` into single rewrites, and separate `cases` and `induction` branches. They are **untested here**, so they ship as a separate, flagged view, not the default, with replay rates reported. The January default stays the ATOM rule unless a pilot shows that the finer view is better.

Existing views are kept unchanged alongside the new ones. Every release gets an exact digest that Plum confirms before upload.

## Addendum 3: sampling caps, clipped rows, competition batch (30 Dec 2026, Plum)

Input: Ribeiro's v0.5 deep audit, `reports/ribeiro/V05_DEEP_REVIEW.md` (ribeiro-pilots da8ff8d6).

**1. Per-template sampling caps: yes.** Director recommendation, adopted:
- **Weighting:** a family's sampling weight is proportional to the square root of its total occurrences, uniform within the family.
  - "Family" means FormalMath's template or generator family ID; failing that, Ribeiro's filename group.
  - On Ribeiro's numbers this cuts the five numerical families from about 90% to about 6% of Formalpedia draws (V06_DATA).
- **Sources:** balance them explicitly. Mathlib, Formalpedia and new competition data each get a stated share, which Prover-Euler and Science set in the pretraining spec and report.
- **Text:** no deduplication or digit masking of training text.
- **Helper rows:** kept, and region-labelled so their share can be reported.

**2. Rows whose goal is clipped away: dropped by default.** A row is dropped if the model-visible state no longer contains the goal's target.
- **The aim is that v0.6 rows are not clipped away.** FormalMath stores full ordered goals and local context.
- **Default input projection: target-preserving**, as Ribeiro proposed. If the state fits the 1,200-character window, nothing changes, so every row that fits today is identical. If it doesn't fit, keep the first goal's target and fill the remaining budget from the start and end of its context.
- Drop only rows whose target alone exceeds the window.
- Prover-Euler implements it and Science sanity-checks it. Measure first on the training data, then enable it in the pretraining spec:
  - the share of rows changed;
  - collisions;
  - the share of actions whose names survive.
- The 1,200-character window itself is unchanged for January.

**3. Competition batch (Ribeiro §5): attempt it inside the v0.6 freeze.** Plum notes that agent throughput allows it.
- Scope: about 1,000 competition problems that already have verified Lean proofs, by subject as in Ribeiro's table, from approved sources (NuminaMath-LEAN, Compfiles, the Drive corpus and similar).
- Requirements: parent problem IDs, the family holdout, and a contamination screen against miniF2F and PutnamBench.
  - The screen must be especially strict, because miniF2F itself is drawn from competitions (AMC, AIME, IMO, MATH).
- FormalMath decides the achievable size by 3 Jan 23:59 and reports it.
- Autoformalizing new problems, including Plum's own competition problems, is a later step.

## Addendum 4: freeze 5 Jan, data first, Lean 4.37 everywhere (30 Dec 2026 evening, Plum)

**1. The v0.6 freeze moves to 5 Jan 2027 23:59 CET** (from 3 Jan).
- Pretraining starts on 6 Jan. With the 15 Jan 23:59 deadline, the pretraining and posttraining windows now compete:
  - eight days of pretraining would end about 14 Jan, leaving about 1.5 days for posttraining and final evals;
  - the director proposes about 6–6.5 days (6 Jan to midday 12 Jan) with no change to model sizes, leaving 12–15 Jan for EI/RL and evals. **Plum decides.**
- Prover-Euler runs shakedown runs on v0.5.2 (the ATOM fallback) during 1–5 Jan, so infrastructure is proven before the freeze: DDP, resume, streaming, averaging and throughput.
- FormalMath reports the achievable competition-batch size (Addendum 3 §3) by 5 Jan 23:59.

**2. A second data agent, LVR-FormalMath-02 Euler** (Claude Opus 5.5, high effort), started 30 Dec.
- **Role:** it traces released, already-verified Lean 4 proofs and libraries into atomic rows on Lean 4.37 and hands candidate source packages to FormalMath. Sources: Lean Workbook, Goedel-Pset/Prover-V2, NuminaMath-LEAN/Kimina, DeepSeek-Prover data, Batteries/Archive/PFR/Carleson/FLT and similar.
- **Corpus:** FormalMath remains the lead and the only corpus writer.
- **Setup:** branch `lvr-formalmath-02` in proto-lean-corpus, log `docs/formalmath_02/STATUS.md`.
- **Rules:** Slurm only, the ls_math rate rule, a dedicated Drive folder, licence checks, a strict contamination screen, and no proofs newly written by an LLM.
- **Independent cross-check:** Plum separately has an independent auditor building a v0.5-clean fork. FormalMath compares its aggregate counts with v0.5.2 when it arrives.

**3. Model sizes stay fixed: R-LN-inj-100M, D-100M, D-650M. Grow the data toward Chinchilla.**
- **Target:** about 20 training tokens per parameter, so about 2B characters through the model for the 100M runs.
  - FormalMath reports two figures per source: total characters (state + tactic) and clean supervised characters (tactic + EOS).
  - The floor is enough unique data to keep the 100M runs to about 4 epochs or fewer.
- **D-650M will be data-limited:** Chinchilla would need about 13B tokens. It stays the equal-FLOP reference and is read as such.
- **Current position:** after the audit fixes, clean distinct data is about 1.8M rows, so new sources matter more than re-cleaning.

**4. EI statement pool: the five certificate families are excluded.** The families are syracuse, Brocard, RamareSaouter2003, TaoFivePrimes and WeakGoldbach.
- They are excluded from the statement-only pool for EI and self-training.
- Ribeiro manages EI within the current data until v0.6 fixes the underlying problem.

**5. Priority:** FormalMath v0.6 comes first. Ablations (depth, F1–F4) and EI continue in the background under existing approvals. They don't need Plum's attention, and the director handles them.

**6. Lean 4.37.0-rc2 / Mathlib 0c200c9b for everything.**
- **Corpus:** all rows move to this toolchain, including Formalpedia (upstream 4.33.1) and every new source.
  - First recompile unchanged. Most rows are expected to pass.
  - Rows that fail get an agent repair applied directly to the row. They are tagged `migrated=true` and keep their original source revision.
  - Rows are re-traced on 4.37, and the toolchain is recorded per row.
  - FormalMath reports aggregate pass, repair and drop counts per source.
- **Evaluation:** the January evaluation harness (miniF2F Valid/Test, dev panel, PutnamBench) also moves to 4.37, from 4.24 / Mathlib f897ebcf. Prover-Euler owns this.
  - Results produced under 4.24, including Tests 41 and 42, stay valid as recorded but are not directly comparable with January numbers.
  - A small re-baseline (C1/C0 on the dev panel and miniF2F Valid) runs on 4.37 before the January evals. Any statements that fail to elaborate on 4.37 are reported as aggregates.
  - miniF2F Test remains reserved for confirmatory runs.

## Addendum 5: schedule, the version pin, and the auditor's data note (30 Dec 2026 late evening, Plum)

**1. Schedule.** Pretraining starts on 6 Jan, and the posttraining deadline is extended beyond 15 Jan, possibly to 24 Jan. This supersedes the 15 Jan deadline in the main note and the window trade-off in Addendum 4 §1.
- Pretraining keeps its full 8-day window, 6 Jan to about 14 Jan, under the 8-node / 16-GPU working limit.
- The posttraining recipe will be decided later.

**2. Lean version pin, from 1 Jan 2027.** All new work pins Lean 4.37.0-rc2 / Mathlib 0c200c9b: v0.6, the January pretraining runs, the January evaluation harness and posttraining.
- Work before 31 Dec may use any version. Ablations and experiments already approved continue unchanged under their own specs and are not suspended. These are the depth ablation, F1–F4, Tests 41/42 and Ribeiro's pilots.
- This refines Addendum 4 §6: the harness migration targets the January runs and doesn't touch any experiment already in flight.

**3. Independent auditor's data note.** Gemini Neon, at Plum's request: `reports/handoff/notes_from_auditor/2026-12-30_gemini_neon_v06_data.md`. The `v0.5-clean` fork is still uploading. Director rulings:
- **(1) ATOM rule patches: approved, as a named revision (ATOM v1.1).**
  - The patches:
    - exclude every `Lean.Parser.Term.*` kind;
    - exclude `then`, `else`, `Lean.Parser.Termination.decreasingBy`, bare punctuation, and `sorry` / `admit`;
    - break exact-span ties deterministically, one row per (file, start, end), keeping the lowest ordinal.
  - Science patches `scripts/lp_views.py` and reports the removed-row counts per kind. FormalMath applies the patches in the v0.5.2 and v0.6 ATOM builds.
  - Pilot 1's result is attributed to ATOM v1 as run.
  - FormalMath reconciles v0.5.2 with `v0.5-clean`, explaining the delta by the documented differences.
- **(2) 4.37 tracer fields: approved now, before bulk tracing.**
  - Record per row: `is_original`, `is_substantive`, `goals_after`, `used_constants`, `decl_name`, `decl_kind` and `decl_span`.
  - Archive the verified `.lean` source files in a private `sources` artifact. That makes a later term-mode view possible; it is not part of the January training.
- **(3) Deduplication keys: compute them now, because they are lossless.** For each row: `decl_sig_sha256` and `decl_body_sha256`, which give `is_duplicate_helper` and `helper_copy_count`, plus a cross-source `problem_cluster_id` and `proof_variant_idx`.
  - `problem_cluster_id` is the unit for the contamination screen and the family holdout. Report unique clusters and unique supervised characters per source.
  - In the 4.37 migration, each unique helper declaration is traced or repaired once.
  - **Pending Plum:** whether the sampling weights count an inlined helper once per family (director recommendation: yes). Training text stays unmodified either way.
- **(4) Failure traces.**
  - The `abortTactic` error-message fix goes into the 4.37 January harness (Prover-Euler).
  - `log_fail` archiving of search dumps is approved for January EI. It is used for F4 only if Science confirms it doesn't change the F4 protocol or its outputs.
  - Pilot A (negative-aware tactic loss, ≤10 GPU-h at 21M) is queued for a Science spec and runs in January after F1–F4.
  - Pilot B (repair and backtracking trajectories) is parked until after the posttraining deadline.
  - All traces stay private.

## Addendum 6: helper weights, the 16× data goal, DeepSeek-Prover-V1, names (30 Dec 2026 night, Plum)

**1. Helper sampling weight: yes.**
- An inlined helper declaration (same `decl_body_sha256`) counts once per family when sampling weights are computed. This settles the pending item in Addendum 5 §3(3).
- Training text is unchanged, and no row is deleted.

**2. v0.6 volume goal: 16× the current clean supervised data.**
- **Stretch target:** about 2B clean supervised characters (tactic + EOS), against about 124.6M in the clean core today (auditor note §0). Plum's goal is ambitious and accepted as a stretch.
- **Committed floor:** about 0.5B unique supervised characters.
- **Feasibility report:** FormalMath-01 and FormalMath-02 deliver one by **31 Dec 12:00 CET**, based on the pilots, covering:
  - per source: verified pass rate on 4.37, ATOM rows per proof, supervised characters per proof, and the share remaining after dedup;
  - core-hours per 1,000 proofs;
  - the projected total by 5 Jan.
- **Bottlenecks expected, with the proposed fix for each:**
  - **Supply of released verified proofs.** Fix: widen the survey beyond the current plan to other public verified-proof releases, such as self-play and expert-iteration prover datasets, after licence checks and FormalMath admission. If released supply still falls short, the only route to 16× is new verified proofs generated by open-weight provers on our statement pools. That would lift the "no proofs newly written by an LLM" rule, which is Plum's decision.
  - **Re-verification compute on 4.37.** Millions of proofs at about 10–60 s each. Fix: more concurrent CPU cores through 5 Jan (Plum decides).
  - **Migration repairs at scale.** Agent repair per row doesn't scale to millions. Fix: mechanical repair from Mathlib deprecation aliases and rename tables. Drop what still fails, report the drops, and keep agent repair for small, high-value sources.
  - **Duplication.** Many releases share the same statements, so unique counts shrink. This is measured with `problem_cluster_id`; sqrt family weights limit skew.
  - **The 5 Jan freeze.** Anything not ready is reported as a shortfall, not rushed in.

**3. DeepSeek-Prover-V1: dropped.**
- The dataset card says only "license: other / deepseek-license", with an empty LICENSE file. Its text covers the code (MIT) and the models (Model License), not the data. No clearer provenance was found.
- It is small (27,503 proofs), and its competition-style statements carry high contamination risk.

**4. Agent names** (Plum renamed the threads; "Prover" now means only the model):
- LVR-Engineering Zahedi
- LVR-Engineering-01 Euler (formerly Prover-Euler)
- LVR-FormalMath-01 Euler and LVR-FormalMath-02 Euler
- LVR-Science-01 Swart
- LVR-Science Ribeiro

Branches and log paths are unchanged.

## Addendum 7: searched proofs allowed; CPU limit unchanged (30 Dec 2026 night, Plum)

**1. CPU cores:** postponed. The existing concurrent limits stay until at least 31 Dec.

**2. Searched proofs are allowed where no upstream proof matches.** This relaxes the "no proofs newly written by an LLM" rule in Addendum 3 §3 and Addendum 6 §2.
- **Scope:** a proof found by search (an open-weight prover, our own models, or any other method) may enter v0.6 when no released verified proof exists for that statement.
- **Requirements:**
  - every proof is verified on Lean 4.37.0-rc2 / Mathlib 0c200c9b;
  - each row is tagged `proof_origin` = `upstream`, `migrated` or `searched`;
  - the dataset card documents the search method: model and revision, its licence, sampling settings, attempt budget and verification.
- **Screens:**
  - The existing contamination screen applies unchanged, by `problem_cluster_id`.
  - A **vacuity screen** is added: drop or flag statements whose hypotheses are contradictory, or that close without using the goal. Autoformalized statement pools contain such cases.
- **Statement pools, in order:** Lean Workbook unproved statements, Goedel-Pset, NuminaMath-LEAN, then others. Their statements are already formal Lean.
- **Compute:** search runs within the existing concurrent limits on ls_math (≤16 GPUs across all our jobs, CPU as before). It must not displace the January pretraining reservation from 6 Jan.

**3. New natural-language competition sources** (AoPS, TMO, POSN, IMC, ICMC and similar) are possible, but need autoformalization first. They are secondary for volume and are not started yet:
- they need licence and terms review;
- a statement-fidelity check;
- exclusion of AMC, AIME, IMO, MATH and Putnam material, which overlaps miniF2F and PutnamBench.

Recent problems from these competitions are also candidates for a fresh, uncontaminated evaluation set.

## Addendum 8: v0.5.1 closed, v0.5.2 on hold, v0.5-clean is the fallback; new candidate sources (30 Dec 2026, about 22:10 CET, Plum)

**1. The v0.5.1 auxiliary check is closed.** Attempt 4 (job 26891598) failed with a `ValueError` in the hit-search stage after 1 h 02 min, and there will be no attempt 5.
- Plum's reading: four failures point to a defect in the submitted code, or at least to exception handling too weak to give a usable result. Either way, no result came out.
- The risk from protected statements copied into auxiliary declarations remains residual risk on v0.5, as the v0.5 card already states.
- The v0.6 admission screen covers this risk by construction: per-declaration `decl_name` and `used_constants` from the 4.37 traces, and `problem_cluster_id`.

**2. v0.5.2 is on hold.** The independent clean fork `plumsirawit/LVR-FormalMath-v0.5-clean` is the current fallback for January pretraining if v0.6 misses the freeze.
- It is at HF revision `f096bfc55be3e89985980016bbc52545ad4b47ea`, Apache-2.0, with `computational_certs` as a separate config.
- FormalMath-01 verifies it: SHA256SUMS, the aggregate counts in `audit_summary.json`, and a reproduction of `build_v05_clean.py` as a Slurm job.
- It inherits v0.5's residual auxiliary risk.
- Its multiline-container rule differs from Pilot 1's ATOM rule, so any fallback use records that difference.

**3. New candidate sources.**
- **`nvidia/Nemotron-Math-Proofs-v1`** (revision `3b328da0`, CC-BY-SA-4.0, a 29.5 GB JSONL file): about 900k Lean 4 proofs, found by Goedel-Prover-V2-32B and verified by the compiler.
  - The statements are about 550k formalizations, by gpt-oss-120b, of proof problems from AoPS, Math StackExchange and MathOverflow.
  - Most of the file is reasoning text; only the final Lean proofs are traced.
  - It goes into FormalMath-02's pilot.
  - **Licence:** CC-BY-SA requires share-alike for derived rows. They go in a separately licensed config, and Plum decides on publication.
  - **Vacuity screen required:** the card itself reports placeholder definitions. Admit a proof only if its axioms are limited to `propext`, `Classical.choice` and `Quot.sound`.
- **`PrincetonPLI/Goedel-Prover-V3-train`** (CC-BY-SA-4.0): agent trajectories over about 1.3k tasks only, on Lean 4.34. Low volume, so it is not a priority.
- **Goedel-Prover-V3** (`PrincetonPLI/Goedel-Prover-V3`, Apache-2.0, 27B, base Qwen3.8-27B, released 3 Dec 2026) is a candidate prover for searched proofs. See the director's report to Plum; it is not adopted yet.

## Addendum 9: lightweight acquisition, native Lean, kernel-decision time sinks, v0.6 repo, FormalMath head (30 Dec 2026, about 22:40 CET, Plum)

**1. Keep acquisition lightweight.** Use the simplest correct pipeline: download, then extract, then verify and trace in one pass, then a screen, then parquet. Extra receipts, custody layers, review cycles and bespoke wrappers are avoided, because each one adds delay.

**2. Use a natively compiled, optimized Lean 4.37.0-rc2 on Euler**, not the precompiled release binary.
- It is built once from the exact tag as a Slurm job (Release, optimized for the partition's CPU type, pinned with `--constraint`) and shared across the FormalMath track. The build flags are recorded in the v0.6 manifest.
- **Runtime:** long-lived workers that elaborate the Mathlib header once, one worker per core, per-proof time and heartbeat limits, and few large array tasks.
- **CPU:** the FormalMath track uses up to 256 concurrent cores on ls_math until at least 31 Dec.

**3. `native_decide` and `decide +kernel`.**
- `native_decide` proofs are dropped by text prefilter before compiling: they are inadmissible because of the `Lean.ofReduceBool` axiom.
- Heavy kernel-reduction `decide` proofs get a hard per-proof time limit and are dropped on timeout.
- The five certificate families are subsampled, a capped number of files per family, for the 4.37 migration, instead of recompiled in full. Sampling weights still use sqrt(original family size).

**4. v0.6 starts now** as a private local dataset repo on Euler scratch. It is seeded from v0.5-clean (`f096bfc5`), with the Formalpedia rows migrated to 4.37. Nemotron-Math-Proofs-v1 is added (best 1–2 proofs per proved statement first, CC-BY-SA rows in a separate config), then Goedel-V2 SFT if time allows. Finished configs are mirrored to Drive. No HF upload without Plum's exact-digest approval.

**5. Organisation.**
- **The FormalMath track gets a head agent, LVR-FormalMath-03 Euler (Gemini Neon).** It supervises all FormalMath jobs and agents (FormalMath-01, FormalMath-02) and sets their split.
- **The director keeps the high-level view** across the three tracks, FormalMath, Engineering and Science, and hands day-to-day data acquisition to FormalMath-03.
- **Launch is pending:** the Euler environment's link allows only auto mode, which the Gemini provider doesn't support. Plum chooses how to host it.
