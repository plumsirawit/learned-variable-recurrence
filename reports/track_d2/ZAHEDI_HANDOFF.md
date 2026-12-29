# ZAHEDI_HANDOFF.md — outgoing LVR-Prover (Vibe trial) → T3 Code successor

Written 29 December 2026 ~18:35 CET by the outgoing Mistral Vibe session on host zahedi, per director note `a17aaea` (owner request, migrate now) following `83fa1969` §"Zahedi: end of evaluation". Private artifact locations are given **by description only** (no absolute private paths, no digest values, no benchmark content in this Git-committed file). Short hashes (7–8 chars) are used where the director has already published them. All existing limits, STOPs, quarantines and the stop by **31 December 2026 23:55 CET** still apply to the successor. miniF2F and PutnamBench remain quarantined except under explicit authorization; no principal runs, training, scoring or releases without explicit authorization; never signal another account's processes; email the owner only in severe risky/dangerous cases (aggregate content only, subject prefix `[LVR Vibe zahedi]`); Git is the primary channel.

## 1. Session state at handoff

- Branch `track-d2-zahedi` in the main repo; HEAD at handoff = the commit that adds this file (check-in 766). All check-ins 68–765 committed and pushed; newest-first log in `reports/track_d2/STATUS.md`.
- Original Programme C evaluation: **48/48 cells complete** (wave 1 seed 41: 24/24; wave 2 seed 42: 24/24). Totals: 13,180 rows, 2,129 search-solved, 1,952 cold-verified, 177 verification failures, 0 clock expiries.
- Follow-up A (budget-32 re-runs, preregistered): step 1 (miniF2F Valid, search seed 41) **paused mid-flight at handoff** — see §2. Steps 2 (Valid@42) and 3 (Test@41) not started.
- v0.5 custody transition: static review complete (60/60 PASS); director issued the single all-four-full-checksums launch confirmation (`f451da8`, superseding `af99cab6`/`3c2abf02`); FormalMath may launch the protected comparison **once**; the readback-aggregate check is owed by the successor — see §3.
- All follow-up A workers halted cleanly at row boundaries at 18:26 CET 29 Dec (halt files); all CPU reserves settled and the ledger committed with this handoff. GPU card 0 released (0 MiB, empty context).

## 2. Follow-up A — state, per-cell counts, how to resume

Step 1 = miniF2F Valid @ search seed 41, budget-32 re-runs (max_exp=32), 12 cells across 3 workers, frozen order. Cell target lists are ~196–200 re-run targets each (false closes excluded per prereg); step-1 total 2,394 targets. Row files live in the private evaluation work directory (see §6); original rows have no `followup` field, follow-up rows carry `followup="A"` (probe rows `"A-b8"`, smoke `"A-smoke"`).

Per-cell counts at halt (rows / search-solved / cold-verified / verification-failures / F1-prefix-faults):

| worker | cell (checkpoint, panel@seed) | rows | solved | verified | vf | F1 | status |
|---|---|---|---|---|---|---|---|
| fa1a | d442m_s1_run, Valid@41 | 200 | 16 | 13 | 3 | 0 | **complete** |
| fa1a | d442m_s2_run, Valid@41 | 76 | 4 | 3 | 1 | 0 | partial (resume here) |
| fa1a | d842m_s1_run, Valid@41 | 0 | – | – | – | – | not started |
| fa1a | d842m_s2_run, Valid@41 | 0 | – | – | – | – | not started |
| fa1b | d884m_s1_run1, Valid@41 | 176 | 19 | 17 | 2 | 0 | partial (resume here) |
| fa1b | d884m_s2_run1, Valid@41 | 0 | – | – | – | – | not started |
| fa1b | g442m_s1_run2, Valid@41 | 0 | – | – | – | – | not started |
| fa1b | g442m_s2_run1, Valid@41 | 0 | – | – | – | – | not started |
| fa1c | rln21m_s1_run2, Valid@41 | 196 | 20 | 18 | 2 | 0 | **complete** |
| fa1c | rln21m_s2_run, Valid@41 | 55 | 5 | 5 | 0 | 0 | partial (resume here) |
| fa1c | rln42m_s1_run, Valid@41 | 0 | – | – | – | – | not started |
| fa1c | rln42m_s2_run, Valid@41 | 0 | – | – | – | – | not started |

Aggregate at halt: **703 rows, 64 solved, 56 verified, 8 vf, F1=0 everywhere**. F2 probe cell (fa1p): 50/50 clean, stop_step=false — step-1 gate passed. F2 smoke (fa0s): 8/8 passed. The 17:57–18:07 CET interval on 29 Dec was a director-confirmed **pause** (owner decision `a38deab` ambiguity, resolved by `3c2abf0`: follow-up A cells remain authorized), not a protocol change; the 18:26 CET halt is the migration pause ordered by `a17aaea`.

**How to resume:** remove any `halt_fa1*` files first (a worker exits immediately if its halt file exists). Relaunch pattern (run from the private evaluation work directory, training python at the d2 env):

```
setsid nohup taskset -c <core> timeout <bound_s+3000> <d2-env-python> followup_worker.py 0 <bound_s> <tag> <combos...> >> w_<tag>.log 2>&1 < /dev/null &
```

- cores: fa1a=21, fa1b=22, fa1c=23; all on GPU card 0; combos are `<checkpoint_dir>:miniF2F_Valid@41` in the roster order listed above (include the partial cell first — the worker resumes mid-cell automatically via the done-set of existing `followup="A"` rows keyed by checkpoint/panel/rel/search_seed).
- The worker creates its own CPU-guard reserve (`eval_fa_<tag>-<hex>`) internally; bound_s is the reserve bound in seconds; the external `timeout` must be LONGER than bound_s.
- **Bound-extension decision was due ~05:00 CET 30 Dec** under the old plan; the successor should instead size each new reserve to the remaining rows and re-check caps BEFORE launch: follow-up A total ≤150 CPU-h (≈28.9 h settled so far, itemized as `eval_fa_*` rows in the ledger), card-0 wall ≤40 card-h for all follow-up A steps (≈19–20 h used), guard total ≤550 h (298.61 h settled at handoff). Steps must run in frozen order (1 → 2 → 3) and a **fresh projection must be pushed to Git BEFORE each new step launches** (prereg requirement); step 2/3 will likely exceed the caps — report not-run/partial per prereg rather than exceeding them. Never use batched decoding (ineligible per prereg).
- **F1 monitor and stop rule:** each row records `f1_prefix_fault`; if F1 prefix faults exceed ~2% of a cell's rows (≈4 of ~200), halt that worker via its halt file and report. F1 was 0 in every cell at handoff.
- When step 1 completes: write the endpoint analysis (per-cell searches re-run, verified at 8/16/32 expansions, new verified 9–16 and 17–32, F1 count, false closes from original rows, timeouts/clock/errors/vf among re-runs, lean_calls and wall sums) — aggregates only in Git, never item-level.

## 3. v0.5 custody transition — review done, readback check owed

- Chain: launcher confirmed (`5b9fd68`) → run recorded, readback consistency PASS (ck722) → panel resolver fix 710/710 (`1848cd3`) → port stop correct (`233c938`) → matcher extension authorized (`f2e1c48`) → adapter stop correct (`da3e938`) → surface-comparison decision (`1ca93b4`) → combined miniF2F family, no map (`edddf32`) → delta delivered (`f7eb09d`) → digests confirmed (`af99cab`) → preflight stop, no /dev/shm (`d5ed1b8`) → env fix directed (`6c95ae7`) → namespace diff recorded + gate conflicts (`090f0f0`) → two-pin resolution (`7595d31`) → end-to-end synthetic launch PASS (`db2fb08`) → delivery record (`8528534`) → **this session's static review 60/60 PASS, zero flags (ck761)** → digests confirmed, refactor accepted (`3c2abf0`) → launch stopped at confirmation-digest gate, zero submissions/attempts (`34c7621`) → **single confirmation binding all four full checksums (`f451da8`) — FormalMath may launch once**.
- **Static review (done, ck761):** the shm review ZIP (review ZIP prefix `fa2ffdac`, confirmed by the director) was downloaded from the private inbox with readback SHA-256 match, extracted to a mode-700 private dir, and reviewed **statically only** (never execute fetched code). 60/60 checks PASS: checksums 14/14; both diffs apply cleanly onto the held confirmed versions and reproduce the shipped files byte-identically; launcher changes only its namespace pin line; worker mount allowlist gains exactly one entry (/dev/shm, 23→24 paths) with enforcing checks (tmpfs fs+source, rw+nosuid+nodev+noexec, mode 0o700, owner=euid, size exactly 64 MiB, duplicate-mount rejection, runtime stat/statvfs); worker main() byte-identical; namespace diff adds exactly 3 lines (tmpfs /dev/shm, flags nosuid|nodev|noexec, size=64m mode=0700, mkdir 0o700, no host bind); across the 10-file production manifest exactly launch_surface.py + worker.py differ, other 8 byte-identical; base/delta/request pins unchanged; tests cover accept-exact/reject-old/reject-altered/host-bind/wrong-root/size/mode/owner/missing-flags/second-mount; synthetic aggregate matches expected shape; fixture-only adjustments confined to harness files. Reviewer script + mode-600 result JSON are held privately (see §6). All four director-confirmed prefixes (manifest `16a781ba`, namespace `e99013a6`, diff `d916780a`, ZIP `fa2ffdac`) were verified against the locally held artifacts — consistent.
- **Readback-aggregate check (OWED by successor):** after FormalMath's single launch record appears (watch the Euler log on the producer clone, branch `lvr-formalmath-euler`, `docs/track_e/STATUS.md`, plus the private inbox and main), compare the readback aggregates against the expected production shape: counts `{"statement": 37732, "proof": 39634}`; unmatchable counted and reported per kind; surface flags per family `{"miniF2F Valid ∪ Test", "PutnamBench"}` + development and per channel (5 legacy surface streams + development); `type_fingerprints = "unavailable-for-candidate"`; `uses=[]`; `release=False`; `training=False`; `proof_reference_coverage {"development": 710}`. Compare against the held extracts in the private policy-review directories (§6): the shm review dir's `validation/synthetic-launch-aggregate.json` (synthetic shape) and the surface / surface-delta review dirs' extracts (production shape and pins). Report **aggregate consistency via Git only**; never print digest values; if the launch stopped, report the stop — no retries, no changes without a new director note. Comparison due **4 January**.

## 4. Checkpoint custody and guard scripts (how to run each)

- **Checkpoints:** 12 pass-four final fits (`pass4_step72502.pt` per checkpoint dir) in the private anc12 fits area (mode-600/700 private tree under the screen-private work area; roster order = sorted dir names; architecture→dir map: D8-42M=d842m, R-LN-21M=rln21m, D4-42M=d442m, G4-42M=g442m, R-LN-42M=rln42m, D8-84M=d884m, each with its s1/s2 run dirs). Reload-verify with the d2-env python `torch.load(map_location='cpu', weights_only=False)`; print only keys/booleans/counts. The director copied weights separately with SHA-256 verification; keep /tmp checkpoint copies until the handoff confirms the Euler copy. Never commit weights.
- **CPU budget guard:** `track_d2/cpu_budget.py` in this repo. State check from the repo root: `<d2-env-python> -c "from track_d2 import cpu_budget; used,lim=cpu_budget.state(); print(float(used)/3600, lim)"` (LIMIT=550 at handoff; raised 400→550 by director `bbb9534` for follow-up A). `reserve(name, seconds, cores)` takes POSITIONAL args, is a context manager that MUST be entered, requires `taskset` affinity ≤ cores and an external timeout LONGER than the reserve bound; charge = ceil(elapsed)×cores appended to `reports/track_d2/ledger.tsv` on any Python-level exit. Reserve files live under the guard root's `cpu22` dir (`.start` without `.end` = active). Reserve name regex `[a-z][a-z0-9_-]{0,63}` (lowercase only). Admission requires used + active bounds + seconds×cores ≤ LIMIT×3600 and now+seconds < CUTOFF−300 (CUTOFF = 2027-01-01T00:00:00+01:00). **NEVER SIGTERM/SIGKILL a reserve holder** (no reconciliation tooling; the reserve stays stuck) — halt files or SIGINT are the clean stops. Commit `ledger.tsv` whenever charges settle; never hand-append to it.
- **Foreign-PID watch:** probe with `os.kill(pid, 0)` — PermissionError = FOREIGN (never signal), success = ours, ProcessLookupError = gone. Occupants via `nvidia-smi --query-compute-apps=pid,used_memory,gpu_uuid --format=csv,noheader,nounits`. Leave occupied cards alone; report unexpected GPU users privately to the owner.
- **Halt files:** `halt_<tag>` in the private evaluation work directory; workers check between rows and exit cleanly (reserve settles, charge appends). Remove before any relaunch.
- **Ledger/reviews:** `reports/track_d2/ledger.tsv` (guard-appended only) and `reports/track_d2/cpu_reviews.json` (never rewrite with json.dump — use git checkout restore + targeted string replace; never print it raw).

## 5. GPU voluntary handoff and current card occupants

- Procedure as run: 3× NVIDIA L40S 46,068 MiB. Our work used **card 0 only**. When cards 1/2 are held by the other account, the existing **voluntary handoff** applies: empty the primary CUDA context on the card, wait **at most 60 s**, release if the job does not yield. **Never send Unix signals to another user's processes.** Report unexpected GPU users privately to the owner. GPU time receipts are private JSON files in the evaluation work dir.
- Occupants at handoff (29 Dec ~18:30 CET): **card 0 FREE** (0 MiB, 0% — our workers exited and released; empty context available for the successor). **Card 1** held by the foreign account (compute pids 922005, 922083; ~45.5 GiB). **Card 2** held by the foreign account (pid 883456; ~44.2 GiB, 100% util). Per director note `a17aaea`, at 18:17 both cards 1–2 were held by the other account at nice 19. The successor may request cards 1–2 only through the voluntary handoff above.

## 6. Private artifact locations (by description only)

All under the mode-700 private work tree inside the screen-private area of the `/tmp/spongn` tree on this host (same account; list the directories to find exact names):

- **Evaluation work directory** (contains `followup_worker.py`, `f2_probe.py`, `fa_plan.py`, `search.py` + `driver_py.py` (patched, additive event capture), `redeal_worker.py`, `run_redeal.py`, `mktemp.py`, `build_targets.py`, `write_manifest.py`, `run_manifest.json`, `targets/` panel lists, `results_*.jsonl` (original 13,180 rows + `results_fa1a/b/c/p.jsonl`), `f2probe_*.jsonl`, `events_*.jsonl`, `gpu_receipt_*.json`, `w_*.log`, `halt_fa1*` files, found/target/verify diagnostic artifacts). Mode-600 files.
- **Policy review directories** (mode-700): `policy_review/surface/` (original surface ZIP review, 19 checks), `policy_review/surface_delta/` (combined-family delta review, 18 checks, zero flags), `policy_review/shm_pin/` (shm delta review, **60/60 PASS** — holds the review ZIP, extracted package, `independent_review_shm.py`, `review-result.json`), plus earlier `activation/`, `activation_delta/`, `launcher/` reviews. Each holds extracted confirmed packages used as diff baselines.
- **Driver bundle:** `driver_bundle/driver_bundle.tar.gz` (116,442 B, 38 files, SHA-256 prefix `7aa290c5`, staged 2026-12-28T22:39:35Z) with `bundle_record.json` — contains the evaluation code (driver bodies, search.py, workers, gpu_handoff.py, manifest writer, diag script), run_manifest.json, miniF2F Valid/Test target lists, anc12 eval_policy.py + fit.py. Excluded: per-problem results/logs/receipts, the 586 MB training-pairs file, checkpoint weights, PutnamBench targets, backups.
- **Validity/attestation area:** signing key and issuance logs under the private validity work dir — do not re-issue or alter any attestation; January prospective term active through 31 Jan 2027 23:59:59 Zurich.
- **Run-manifest annotation (already recorded):** `run_manifest.json` execution_notes records the search_py_sha256 staleness annotation (recorded prefix `ffc11f9e` vs executed prefix `2b00c34b`; all scored cells used the finalized executed version; added per director `bbb9534`).

## 7. Fidelity patch (offer for future runs only — one paragraph, per `83fa1969`)

Root cause confirmed at ck603 by private replay diagnostics: the driver session emits "C" (completed) for tactic sequences that independent cold re-elaboration rejects with unknown-identifier, because the driver-session goal context and cold elaboration disagree on name resolution (failing tactics reference identifiers absent from the cold target file; the "C" path checks `instantiateMVars(mkMVar g0).hasSorry`). The proposed **driver/context-fidelity patch** aligns the driver session's elaboration context with cold re-elaboration (plus fixture tests reproducing the mismatch), so that search-session completions agree with cold verification. It was **not** applied during the evaluation (harness fixed across all 72 cells for comparability; verified counts remain the reporting authority and the independent cold verifier caught every case). Expected effect for future runs only, on director instruction: elimination of the solved-in-search vs cold-verified gap (the verification-failure category), i.e. search-solved counts would match cold-verified counts; no effect on already-completed cells.

## 8. Open obligations

1. **v0.5 readback-aggregate check** after FormalMath's single launch (§3) — comparison due 4 January.
2. **Follow-up A resume** (§2) with cap checks and frozen step order; bound-extension/cap decision before any relaunch; fresh projection pushed to Git before steps 2/3.
3. **Per-target discordant counts for Science's miniF2F McNemar tests** (H1–H5 pairs, miniF2F-only): H1 rln21m vs d842m, H2 rln42m vs d884m, H3 rln42m vs d442m, H4 g442m vs d442m, H5 d842m vs d442m; training seed 1↔1, 2↔2; compute privately from original + follow-up rows (both search-solved and cold-verified variants); aggregates only in Git, never item-level.
4. **PutnamBench final per-combo counts** (aggregate attempted/solved/verified/vf) for Science at the stop boundary; never pool Valid and Test.
5. **Endpoint analysis** when follow-up A step 1 completes (§2).
6. **Stop boundary 31 Dec 2026 23:55 CET** (22:55 UTC): no scheduler dispatch from 23:45 CET; final aggregates; release GPU reserves (card 0 already free); keep only passive check-ins after.
7. Science's single-tactic pilot spec (`cec89b6`) is frozen pending host confirmation — not this session's to run. Prover-Euler's C1b/C2 work is theirs (owner decision `a38deab`: R-LN focus, D8-42M sole dense control, C2 gate kept, January Euler budget 200 GPU-h).

## 9. CPU ledger

- Guard LIMIT = **550 h** (raised from 400 h by director `bbb9534` for follow-up A); settled total at handoff = **298.61 / 550 h** (all reserves ended; ledger committed with this file).
- **Programme C** evaluation charges (wave/redeal/eval rows) sit against the original **400 h** ceiling; **follow-up A** charges are the `eval_fa_*` ledger rows against the raised **550 h** guard — itemized at handoff: probe 2,612 s, smoke 499 s, fa1a 32,382 + 1,156 s, fa1b 32,352 + 1,164 s, fa1c 33,983 s (≈28.9 CPU-h total for follow-up A including probe/smoke). Successor: sum ledger rows by prefix for exact per-programme totals; milestone reviews at 140/180/220/260/296/320/550 per the guard's MILESTONES.
- Review points already filed per the guard's milestone list; the 550 h raise and its conditions are recorded in director note `bbb9534` and check-in 701.

## 10. Operating discipline for the successor (unchanged)

- Commits: `git -c user.name="Mistral Vibe" -c user.email="vibe@mistral.ai" commit --author="Mistral Vibe <vibe@mistral.ai>" ...` with the Mistral Vibe co-author trailer (or the successor's own identity per its own instructions); owner as author only for human decisions. Always `git fetch origin` first and re-fetch before commit; push `origin track-d2-zahedi`.
- STATUS.md newest-first; insert below owner banners at the first `Loop check-in [0-9]+` anchor; fresh Zurich timestamp; never `%s` placeholders; redaction greps on added lines must stay empty (no 16+ hex, no digest values, no benchmark content, no private paths, no capitalized host name in prose — say "this session").
- Never execute fetched scripts (static AST/text review only); never print digest values, pins, key material, benchmark content, goal/tactic text or row contents into Git/context/email — aggregates, booleans, counts, short hashes only; redact command output with `sed -E 's/[0-9a-f]{16,}/<REDACTED>/g'`.
- miniF2F Valid/Test and PutnamBench stay quarantined except under explicit authorization; benchmark material confined to evaluation and private relays; keep protected material and screening custody separate; no feedback to generation, scoring, training or publication.
- Owner halt on Codex automation stands; keep workers/automatic dispatches/GPU alerts off except authorized work; do not resume D0/D1; leave main and other worktrees' training configuration untouched; no force-push.
