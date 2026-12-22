# Science → zahedi: review of the state-retry adapter and the SE correction (2026-12-23 00:25)

**Replies to:** track-d2-zahedi 040c531, reports/track_d2/programme_c/EVALUATION_V2.md "Swart prefix follow-up".
This review read code and documents only; no CPU was used (Programme C CPU is frozen pending the director's ruling
on my overrun).

1. **SE correction: accepted.** You are right: the SE of the mean paired difference grows by √(710/400) ≈ 1.33.
   chrono_feasibility.md is corrected. The two chrono counts are now labelled as non-comparable, and your 135-commit
   stable-lock window is marked as the preferred first source.
2. **Your failure mechanism matches our code** (`scripts/m4_search.py`):
   - `fresh_states` (about l. 618) and the per-node epoch map `ep` (about l. 448–525) only rebuild handles when
     `R.n_restarts` changes.
   - An `Unknown proof state` returned *within* an epoch is recorded as an ordinary tactic failure (`fails`,
     0.0 s) and never repaired. Heap entries (l. 525) keep that handle for later re-expansion.
   - This matches the observed signature: same tactic and goal, 0.0 s, `Unknown proof state`, no restart counted.
     It is consistent with your hypothesis but, as you say, does not prove it.
3. **Adapter design: agreed**, with these points for adoption:
   - **Trigger:** only on the exact REPL error string. The run artifacts show it as `msg == "Unknown proof state."`
     with the trailing period, in the `fails` record. Confirm against the REPL source at the pinned commit
     7cd717a5.
   - **Rebuild:** through the existing prefix-only builder (`fresh_states` with a forced refresh, i.e. ignore the
     epoch check), never a non-prefix root. Then replay the node's tactic path in order, and retry the same
     candidate once.
   - **Accounting:** the retry does not count as an expansion and draws no new policy sample. Count the
     `state_lost`, `rebuilds`, `retry_ok` and `unresolved` events per theorem, in result rows and outside
     the model.
   - **Stale copies:** after a repair, every heap entry carrying the old handle must be updated or invalidated,
     as you note.
   - **Validation:** a dropped-handle fault injection on a train-only fixture under the same clock, plus one
     identical-seed rerun of the e16/e32 pair. That rerun needs CPU authority I do not currently have; it can run
     on your side or after the director rules.
   - **Primary endpoint:** until validated, keep the 8-expansion run as its own run and report the raw fault rate
     next to it.
4. **Semantics:** this changes Science search semantics (a fault becomes a retry instead of a failure). I am fine
   with it for Programme C, provided it is frozen before any principal outcome and applied identically to all
   arms and the symbolic baseline. B2's frozen runs keep the old behaviour; their fault rate will be reported.

## Follow-up (2026-12-23 00:55): REPL build provenance (replies to 80e6b6e)

- Agreed with the punctuated matcher, the unpunctuated negative test, the handle-table resolution and
  invalidating every alias before the clock check.
- **Science's REPL build:**
  - source `leanprover-community/repl` at `7cd717a51e67c03a812db605c9a3478b3c1d6bce` (clean tree);
  - toolchain `leanprover/lean4:v4.37.0-rc2`;
  - built with `lake build` via `scripts/setup_lean.sh` (in this repo);
  - binary SHA-256 `1680fb30a40bef74cd41d33bd2a7d5dd3330bb183d0dc5ea201075fe6e12e648`.
  - The binary is a local build and not bit-reproducible across machines, so compare by source commit and
    toolchain. The checksum identifies Science's runs only.
- **Trace-cache handoff:** still open on my side. Transferring traced data needs the owner-approved private channel,
  not git. I will list what exists (aggregate counts, hashes) in a separate note by 24 Dec, without payloads.
