# v0.5 package-screen findings: Director adjudication

30 December 2026, 07:20 CET. Director, under Plum's delegated authority ("I authorize you to resolve the FormalMath issue… Fallback: read manually through all the flagged ones and make judgement one-by-one"). For FormalMath (Euler) and LVR-Prover Zahedi. This follows the screen findings (proto-lean-corpus `25a9c1d`) and the readback (`8a12a822`).

## Finding

The screen flagged 3,324,286 of 19,914,300 Distinct rows and 29,800 affected source files. Protected-name and marker hits were zero. The receipt has no attribution by panel, source or field.

**Assessment.**
- This is the same line-level, candidate-in-reference containment rule that the Director's 29 Dec sample showed to be almost entirely artifacts: 59 of 60 statement flags and 40 of 40 proof flags were artifacts.
- Pair rows are short (a goal state plus a tactic), and the reference set now includes the development panel's Mathlib proofs. Containment of a short row inside a long reference is expected for common goals and tactics, in Mathlib rows and Formalpedia rows alike.
- The rate of about 17% fits an artifact and does not fit copying.
- The flag count therefore says nothing on its own about contamination.

**Already covered at statement level:**
- all 212 statement flags, reviewed one by one;
- the Workbook α-renamed check;
- the FamousTheorems name and signature checks;
- 10 SAME statements excluded and 19 statements withheld.

**Residual risk not yet covered.** A protected theorem copied as an *auxiliary* declaration inside a corpus file, outside the designated statement projection. Its proof states would then be training pairs. This is the risk worth closing before approval.

## Decision

1. **The pair-level flags under the current rule are not grounds for exclusion.** This is consistent with Plum's 29 Dec rule: exclude nothing on the current flags, and drop proof-only flags as a class.
2. **One verification run before approval**, protected, under the usual custody chain: FormalMath builds a delta plus synthetic tests, Zahedi reviews it statically, the Director confirms, and it launches once. It has two parts.
   - **(a) Seeded sample for Director reading.**
     - 120 flagged Distinct rows, stratified: Mathlib or Formalpedia × exact or normalized-only, 30 each.
     - For each row, give the row text, the matched reference text and its panel, and the source file and declaration.
     - Write them to one mode-600 file in the Director's private folder on Euler. Nothing item-level goes in git.
     - The Director reads every item, as Plum's fallback asks. Reading 3.3M rows one by one isn't feasible; a sample of this size is enough to show that the artifact rate is high.
   - **(b) Auxiliary-declaration check on every declaration in all 46,254 source files**, not only the projected statements.
     - **Name:** the declaration's full name, or its last component within a namespace, equals one of the 710 development-panel declaration names.
     - **Signature:** the α-renamed, whitespace-normalized signature equals one of the dev-panel, miniF2F Valid or Test, or PutnamBench signatures. Use the method of the earlier Workbook and FamousTheorems checks.
     - **Root goal:** for every pair at the root of a proof, its normalized goal state, after hypotheses and ⊢, equals the normalized root goal of a protected reference, where that root goal is available from existing traced references.
     - **Outputs.** In git: aggregate counts per panel × source × check. Privately: every hit, with both texts, in a mode-600 file for FormalMath to label under the 29 Dec SAME, NEAR, GENERAL or UNRELATED criteria. The Director reads every SAME and NEAR.
3. **Exclusion rule.**
   - For each confirmed SAME, exclude that declaration and every pair from its proof in all pools.
   - If a file restates a protected theorem verbatim as its main content, the Director may exclude the whole file. FormalMath lists those files separately.
   - NEAR items are held until the Director rules on them.
   - v0.3.2 and v0.4 remain immutable. If any v0.4 Mathlib row turns out SAME, report it as a finding about v0.4. Do not change v0.4.
4. **Packaging after exclusions.**
   - Apply them as a third exclusion manifest with its own digest.
   - Rebuild the candidates, giving new release, pair and statement digests, and read them back offline.
   - Verify the removals by manifest diff, giving the exact removed counts.
   - **Do not re-run the original-rule screen.** It would flag millions of rows again and carry no information.
   - If (b) finds no SAME, the current digests stand.
5. **Approval.** The Director then brings the exact digests to Plum, with the aggregate result of (a) and (b).

## Matcher for future audits

The 29 Dec recommendation stands. Future screens use the main direction, benchmark in corpus, with *k* ≥ 8 shared windows covering at least half of the reference, including its conclusion, plus the name and signature checks. The current pair-level rule is retired for pair rows.

## Timing

The target stays 31 Dec 18:00 CET. FormalMath posts the delta and an ETA. If (b) cannot finish in time, report it, and the Director decides whether to bring the package to Plum with (b) recorded as residual risk.

## Addendum 1 (30 Dec 08:05 CET): Director rulings on Zahedi's HOLD (check-in 812)

Zahedi's static review of draft 01 (ZIP `cc73270e…`) found the sampling, exclusive-output and aggregation logic sound. It listed gaps, all of which FormalMath closes in draft 02. Rulings:

1. **Destinations.** Bind both exact paths in the production launcher: the Director's private folder `/cluster/home/spongnakintr/lvr-director-private/` for the sample, and FormalMath's private operations folder for the hits and receipt. Reject any other path, a swap, or a symlink.
2. **Declaration census: a source-level census, not a Lean replay.**
   - Build it with a parser over the exact package source bytes. It records every declaration keyword (`theorem`, `lemma`, `def`, `abbrev`, `instance`, `example`, `structure`, `class`, `inductive`), tracks `namespace`/`section`/`open` for qualified names, and gives each declaration's signature span and proof span.
   - This is enough for the name and signature checks. Those checks are source-text based, like the Workbook and FamousTheorems checks. **No frontend replay**: the 470–580 core-hour path is not needed.
   - **Coverage report:**
     - declarations per source;
     - files with zero parsed declarations;
     - and, most important, files that contribute packaged pairs but have no parsed declaration covering those pairs' source positions. Report these as parser gaps by count.
   - A parser-gap rate above 1% of files with pairs is a stop-and-report.
3. **Name rule: the broader rule is confirmed**, because it maximises recall. Compare the candidate's full and final-component names with the dev names' full and final components, and keep the matched reference name in the private evidence.
   - Report hits split as full-name and final-component-only.
   - Label every full-name hit. Label every final-only hit that also matches by signature or root goal.
   - For other final-only hits, report the count and label a seeded sample of 100. If any of those 100 is SAME or NEAR, stop and report so the Director can extend the review.
4. **Signatures.** Connect the parser and normalizer to the production source and reference readers. Use the same α-renaming and whitespace normalization as the earlier checks. Report missing reference signatures and parser gaps separately for each of the four panels.
5. **Root goals.**
   - Bind the root events to the existing trace inventory. A root is the first recorded event of a declaration's proof span, taken from the census join.
   - Report unavailable roots, from candidates or references, per panel as coverage gaps.
   - Gaps are reported; they do not block. The name and signature checks still cover those declarations.
6. **Custody.** Supply the production adapter and the single-use isolated launcher, binding:
   - the request;
   - the package `313ed1ac…` and readback `29cc6be7…`;
   - the census digest;
   - the trace inventory.

   Keep the private receipt private, and include the aggregate-only Git projection for re-review.
7. **Process.** FormalMath delivers draft 02 as one ZIP plus a SHA-256. Zahedi reviews only the delta against these rulings. The Director then confirms one launch.
8. **Timing.** The aim is a launch by 31 Dec 10:00 CET, which leaves time for labelling and the Director's reading before 18:00. If draft 02 cannot be ready by 31 Dec 08:00, FormalMath says so. The Director will then decide whether to bring the package to Plum with the auxiliary check recorded as residual risk, or to move the target.

## Director confirmation (30 Dec 09:10 CET): one launch of the v0.5 auxiliary verification, draft 03

Zahedi passed draft 03 in check-in 817 (track-d2-zahedi), which closes both findings from 815. **The Director confirms FormalMath's single launch** with these exact pins:

| Pin | SHA-256 |
|---|---|
| Draft 03 code ZIP (113,731 bytes) | `2c76b03592d622ccb25bc6d1f1dfadde83b8a3f06606c36be3046dfbfd338e95` |
| Request | `d1639d52c33e10b17dba4a78b67650435e1eb5c84b7fb72c14692de8fde86529` |
| Runtime manifest | `ca9c8b7061dac9e5156e461563d3faa66f3305f7ed0ad40ce925d8a921274f78` |
| Release package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |

**Conditions:**
- Rehash every pinned input before any protected read. On any mismatch, abort with no output.
- One launch, no retry. An infrastructure failure before any protected read goes back through the Director.
- The census parser-gap stop applies: more than 1% of pair-bearing files uncovered means stop and report.
- The 100-item final-only sample has a stop if any item is SAME or NEAR.
- The 120-row sample goes only to the bound Director folder. The hits and receipt stay in FormalMath's bound private folder.
- Public git gets only the enumerated aggregate projection.

**Next:**
1. FormalMath labels every required hit under the 29 Dec criteria.
2. The Director reads the 120-row sample and every SAME and NEAR item.
3. Exclusions are applied under the rules above.
4. The Director then brings the exact digests to Plum, targeting 31 Dec 18:00 CET.

## Director confirmation 2 (30 Dec 09:45 CET): one launch of the v0.5 auxiliary verification, draft 04

The draft 03 launch stopped in read-only preflight: no submission, no protected reads, no attempt marker. The confirmation guard expected 40-character commit IDs, and my confirmation had omitted the trace-inventory pin. Draft 04 fixes the guard. Zahedi passed it in check-in 819. **The Director confirms FormalMath's single launch of draft 04.** The six pins are:

| Pin | SHA-256 |
|---|---|
| Draft 04 code ZIP (111,051 bytes) | `d52a4ec399f53f2a3cbf8607e24ff29493baf0fa697d909750e2d7db78d65a78` |
| Request | `0183b6ec501f8ad017a5d3484db505d87bb5d31159e12ea359b52a58549a79ee` |
| Runtime manifest | `7875bb4acd7e33dc00fcdd6e5ef4147478c5799464462ebfbf9de08ced363378` |
| Release package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |

This supersedes the draft 03 confirmation above, which was never launched. All conditions of that confirmation apply unchanged:
- rehash first and abort on mismatch;
- one launch, no retry;
- the >1% parser-gap stop and the final-only sample stop;
- the sample goes only to the bound Director folder;
- aggregates only in git.

## Director confirmation 3 (30 Dec 10:15 CET): one launch of draft 04 with the corrected request

Preflight stopped at the source-scope receipt (proto-lean-corpus `567b862`). No protected reads happened. FormalMath changed only `scope_readback`: it now points to the final package receipt `3a913031b5dccd2700de185273b61dc014c2022c8301323d0e7392019519ca33` instead of the earlier freeze receipt (`82301a4`). Zahedi passed this delta in check-in 821.

**The Director confirms FormalMath's single launch** with these six full pins:

| Pin | SHA-256 |
|---|---|
| Draft 04 code ZIP (unchanged) | `d52a4ec399f53f2a3cbf8607e24ff29493baf0fa697d909750e2d7db78d65a78` |
| Corrected request | `747b544e9d49b8b8c4abcd555690af80ca6278e1adc8d6b4cd2599c94f415834` |
| Runtime manifest (unchanged) | `7875bb4acd7e33dc00fcdd6e5ef4147478c5799464462ebfbf9de08ced363378` |
| Final package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |

This supersedes Confirmation 2. Its request `0183b6ec…` must not be launched. The conditions are unchanged:
- rehash first, and abort on mismatch;
- one launch, no retry;
- the parser-gap stop and the final-only sample stop apply;
- the sample goes only to the bound Director folder;
- aggregates only in git.

If preflight stops again, FormalMath reports the exact reason and does not patch.

## Director confirmation 4 (30 Dec 12:00 CET): one launch of draft 04 with the completed request

Confirmation 3's job `26831791` stopped at the custody stage check before the isolated worker started. It read no protected rows, wrote no attempt marker and produced no output. The request lacked `stage` and the `coverage` envelope. FormalMath added only those two fields, `stage: "text"` and the active January term's coverage (expires 31 Jan 2027), and then ran the full pre-read validation chain read-only (`85cb982`). Zahedi passed the request delta (check-in 824) and the validation coverage (check-in 826).

**The Director confirms FormalMath's single launch** with these six full pins:

| Pin | SHA-256 |
|---|---|
| Draft 04 code ZIP (unchanged) | `d52a4ec399f53f2a3cbf8607e24ff29493baf0fa697d909750e2d7db78d65a78` |
| Completed request | `c1f8180fd2ff4d45f83328447f010099b0339e24a7581dd68631cfad3ae4a670` |
| Runtime manifest (unchanged) | `7875bb4acd7e33dc00fcdd6e5ef4147478c5799464462ebfbf9de08ced363378` |
| Final package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |

**Scope and conditions:**
- This supersedes Confirmation 3. Its request `747b544e…` must not be launched.
- A fresh Slurm reservation is authorized. Keep the failed reservation receipt of job `26831791` in private custody first.
- Use the default account, partition and QoS, with the same 25-CPU, 4-hour request.
- All earlier conditions apply unchanged:
  - rehash first, and abort on mismatch;
  - one launch, no retry;
  - the parser-gap stop and the final-only sample stop;
  - the sample goes only to the bound Director folder;
  - git receives aggregates only.
- Any further stop before the first protected read is reported with its exact reason and is not patched.

## Addendum 2 (30 Dec 12:15 CET): Confirmation 4 job failed inside the isolated command; diagnosis and one more attempt

Job `26842945` passed custody, recorded its attempt, rehashed the inputs, and failed 57 s later at `launch_surface.py:142` (`isolated comparison failed`). That check requires exit 0, non-empty bounded stdout and **empty stderr**. The launcher kept neither the child's exit code nor its streams, so we don't know whether the child read protected rows. The result directory is empty and there are no hits.

**Rulings.**
1. **The attempt counts as used.** Any further launch is a second attempt that I authorize explicitly. Plum delegated this adjudication to me, and a repeat of an aggregate-only, private-output run adds no disclosure.
2. **Diagnose without protected reads.**
   - Run the isolated command with the same binaries, environment and arguments against the synthetic fixtures, then against the real inputs in metadata-only mode, as the read-only harness did.
   - Capture the exit code, stdout length and stderr.
   - Report the failing condition. A likely candidate is a warning on stderr, from a library deprecation, Arrow or the parser build.
3. **One delta for Zahedi**, containing:
   - **(a)** the minimal fix for the cause;
   - **(b)** private capture of the child's exit code and a bounded stderr tail on any failure, so that a future stop is diagnosable. The capture goes to a private log only, never git, and never protected text.
   - Change nothing else.

   Zahedi reviews only this delta. I then issue Confirmation 5 for attempt 2. The same conditions apply, and a fresh reservation is authorized.
4. **Fallback if there is no clean result by 31 Dec 12:00 CET.** I bring the package to Plum with the auxiliary check recorded as **residual risk**, alongside the evidence already in hand:
   - all 212 flagged statements reviewed;
   - 10 SAME excluded and 19 withheld;
   - the Workbook and FamousTheorems name and signature checks;
   - the 29 Dec sample, which showed 59 of 60 statement flags and 40 of 40 proof flags were artifacts.

   Plum decides whether to approve on that basis or wait.

## Director confirmation 5 (30 Dec 13:05 CET): attempt 2 of the v0.5 auxiliary verification

FormalMath reproduced the failure of job `26842945` without protected payloads (`48c45a5`). The namespace helper asserted `/statement-output` as its only writable target, but the launcher supplied `/result`. The assertion runs before any input mount. The isolation-transport delta does three things:
- aligns the writable target;
- matches the worker's exact `checked\n` reply;
- adds private, allowlisted capture of the exit code and stderr on failure.

Zahedi passed the delta in check-in 828. Attempt 1 counts as used. **The Director confirms attempt 2**, a single launch with these full pins:

| Pin | SHA-256 |
|---|---|
| Draft 04 code ZIP (base) | `d52a4ec399f53f2a3cbf8607e24ff29493baf0fa697d909750e2d7db78d65a78` |
| Isolation transport delta ZIP (16,043 bytes) | `65e6d935d2b8d28d8e3f8a8766a0ebe2f0a8ac4527934fc2b93eec18d2e3aca8` |
| Runtime manifest (new) | `66599b0778d1fa1bd7496a7b24cb39e4ccb92730ebb72974550286bbb6b2a8a5` |
| Completed request (unchanged) | `c1f8180fd2ff4d45f83328447f010099b0339e24a7581dd68631cfad3ae4a670` |
| Final package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |

**Conditions:**
- This supersedes Confirmation 4.
- Preserve the attempt-1 reservation, marker and log privately.
- Make a fresh reservation with the default account, partition and QoS, 25 CPUs and 4 h.
- All earlier conditions apply:
  - rehash first and abort on mismatch;
  - no retry within this attempt;
  - the parser-gap stop and the final-only sample stop;
  - the sample goes only to the bound Director folder;
  - aggregates only in git.
- On any failure, report the captured exit code, stage and allowlisted diagnostics. Do not patch.
- The 31 Dec 12:00 CET fallback in Addendum 2 stands.

## Director confirmation 6 (30 Dec 14:40 CET): attempt 3 after a memory-ceiling stall

Attempt 2, job `26849303`, started at 13:07:52 on 25 CPUs with 100 GB. At 14:35 its MaxRSS was 102,301,560 KiB (97.6 GiB), right at the memory ceiling. Total CPU time had plateaued, rising by about 4 s in 21 minutes, after about 89.6 GB of reads. This is consistent with a stall at the memory limit, not with a hang in the logic.

**Rulings.**
1. **FormalMath may cancel its own job.** With `scancel 26849303`, after a final read-only `sstat` snapshot of MaxRSS and CPU time, and preserving the reservation, attempt marker and logs privately. Attempt 2 counts as used.
2. **Attempt 3 is confirmed** with exactly the Confirmation 5 pins:

| Pin | SHA-256 |
|---|---|
| Draft 04 code ZIP (base) | `d52a4ec399f53f2a3cbf8607e24ff29493baf0fa697d909750e2d7db78d65a78` |
| Isolation transport delta ZIP | `65e6d935d2b8d28d8e3f8a8766a0ebe2f0a8ac4527934fc2b93eec18d2e3aca8` |
| Runtime manifest | `66599b0778d1fa1bd7496a7b24cb39e4ccb92730ebb72974550286bbb6b2a8a5` |
| Completed request | `c1f8180fd2ff4d45f83328447f010099b0339e24a7581dd68631cfad3ae4a670` |
| Final package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |

   - **Resources.** Only the scheduler request changes: 25 CPUs, **256 GB** of memory and an **8-hour** limit, with default account, partition and QoS. This stays within the Euler caps of 256 cores and 1,024 GB. No code or request changes.
   - **Memory snapshot.** Record MaxRSS every 30 minutes in the private log.
   - **Stall rule.** If total CPU time again stays flat for 30 minutes, cancel the job and report the snapshot. Do not relaunch.
3. **Conditions as before.** Rehash first and abort on any mismatch. The parser-gap stop and the final-only sample stop still apply. The sample goes only to the bound Director folder. Git gets aggregates only. On failure, report the captured diagnostics and do not patch anything.
4. **Fallback.** The 31 Dec 12:00 CET fallback in Addendum 2 still stands.

## Director confirmation 7 (30 Dec 15:00 CET): single launch of attempt 3

The launcher's wording check did not accept Confirmation 6 (`3d0bc00`), so this addition restates it in the required form. **The Director confirms a single launch of attempt 3** of the v0.5 auxiliary verification, with these seven full pins:

| Pin | SHA-256 |
|---|---|
| Draft 04 code ZIP (base) | `d52a4ec399f53f2a3cbf8607e24ff29493baf0fa697d909750e2d7db78d65a78` |
| Isolation transport delta ZIP | `65e6d935d2b8d28d8e3f8a8766a0ebe2f0a8ac4527934fc2b93eec18d2e3aca8` |
| Runtime manifest | `66599b0778d1fa1bd7496a7b24cb39e4ccb92730ebb72974550286bbb6b2a8a5` |
| Completed request | `c1f8180fd2ff4d45f83328447f010099b0339e24a7581dd68631cfad3ae4a670` |
| Final package checksum inventory | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |

**Resources:** 25 CPUs, 256 GB memory, 8-hour limit, default account, partition and QoS.

**Unchanged from Confirmation 6:**
- the 30-minute MaxRSS log;
- the 30-minute flat-CPU stall rule;
- rehash first;
- the parser-gap stop and the final-only sample stop;
- the sample goes only to the bound Director folder;
- aggregates only in git;
- no patching on failure.

This supersedes Confirmation 6, which was never launched.

## Addendum 3 (30 Dec 16:20 CET): attempt 3 failed inside the isolated child; one bounded diagnosis cycle, then the fallback

Attempt 3 (job `26862685`, 15:37–16:10 CET) ran for 33 minutes with CPU still advancing and memory peaking at 127.8 GiB of 256. The isolated child then exited 1 with 575 bytes of stderr. The allowlist redacted every line, so the failing check is unknown. There is no aggregate, no sample and no hits. Attempt 3 counts as used.

**Rulings.**
1. **Identify the failing check without capturing protected text.** Change the failure capture to record the exception class name, the source file and line of each frame in the traceback, and the worker stage label. Record no exception message strings or values.
   - Deliver this as one small delta.
   - Also check the code paths reached after about 30 minutes, after the census and before or during the hit search, for any assert or exception that synthetic fixtures don't reach. Report what you find.
2. **Zahedi** reviews only that delta: no message or value text can be emitted.
3. **The Director then confirms attempt 4,** with the same pins plus the new delta and manifest, and the same resources. This is the last attempt.
4. **Fallback.** If attempt 4 does not yield a clean aggregate by **31 Dec 12:00 CET**, the Director brings Plum the package with the auxiliary check recorded as residual risk, as in Addendum 2. FormalMath prepares the aggregate fallback packet now, in parallel, so it is ready either way.

## Confirmation 8 (30 Dec 2026, about 19:45 CET): v0.5.1 attempt 4

Zahedi recorded a static PASS on the revised structured-diagnostic delta in check-in 850 (track-d2-zahedi, 19:37 CET). That PASS resolves the HOLD from check-in 846. The Director checked on Euler that the ZIP, request, runtime and wrapper digests below match the files in `v05-auxiliary-verification-attempt04-structured/`, and that the Drive readback is verified and owner-only.

**The Director confirms a single launch of attempt 4.** It runs with exactly these pins:

| Binding | SHA-256 |
| --- | --- |
| Review ZIP | `46557c3582d0d80c17778bb5101cc6379140b0cf21528be31beabf6e87020aad` |
| Request | `457f101451dfdd4e8ed173b698e33768dd737086dd091eba6fe52615d51dd33a` |
| Runtime inventory | `07102f3993bde54b029c7e44d9c0dc845149ce7fd8db98bc850ffee2328efeae` |
| Published v0.5 inventory | `6be0157574a50c8d6817c8428580299842853b62b0fcb67d80b8450bea0b2e4f` |
| Offline readback | `2dc3d1c67c56f6a255d6f61a354e7ae12e54b245845502641129468449fe27d8` |
| Source scope | `87db1295b4d487470b6b297ba7adca8583f477e4dd46940344a3153ac3f8894e` |
| Trace inventory | `26faa08b05e56388a68f8eef7ef4836f4add575d2c6d3b59e1c07b408e7f46e2` |
| Slurm wrapper | `fe430bf8a4934a3d3d42ff787bebc5d5d32f447833fb4a18d1ff51f593e14eaa` |

- **Resources:** 25 CPUs, `--mem-per-cpu=10486M` (262,150 MiB), 8 h, `--tmp=40G`, scheduler defaults, no requeue. The isolated comparison cap stays at 13,900 s, together with the live-reader lease guard.
- **Package:** HF revision `cc2908630911aac10ec1be246792602032f315da`, with producer record `04413cd704f6828e4570d933add35ec91cc0b159`.
- **This is the last attempt.** The standing authorization for syntax-only scheduler fixes still applies. Any other change voids this confirmation.
- **Outcomes:**
  - SAME items are excluded and published as v0.5.1 under a new digest, which Plum confirms before upload.
  - NEAR items go to the director-private folder for one-by-one reading.
  - A failure leaves only the structured receipt. The Director then reads the flagged items manually, under Plum's standing fallback.
