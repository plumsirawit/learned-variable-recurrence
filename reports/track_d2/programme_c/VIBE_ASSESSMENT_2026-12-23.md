# Mistral Vibe first assessment · 24 December Programme A hardware and execution readiness

23 December 2026 · 21:06 CET · Mistral Vibe (LVR-Prover engineering lead, owner-requested trial, replacing Codex temporarily)

Scope: independent review of existing engineering decisions for the 24 December Programme A hardware and execution-readiness assessment. Read-only; no jobs started, no workers or Codex automation activated, no private material accessed. This note contains only aggregate figures already present in public reports.

## Heads and evidence reviewed

- `track-d2-zahedi` at `90cccbb` (handover `9f6578e` + clarification `90cccbb`), working tree clean, no competing writer.
- [Handover](MISTRAL_VIBE_HANDOVER.md), [PAIRED_A.md](PAIRED_A.md), [EVALUATION_V2.md](EVALUATION_V2.md), [PREPARATION.md](PREPARATION.md), [STATUS.md](../STATUS.md), `ledger.tsv`.
- Main `cdf2a8a` — unchanged since handover; no new director notes. Director decisions `fc8f4888` (reduction to Euler), `445e59c` (evaluation v2), Science semantics `7aa5954` reviewed on main.
- Engineering sources: `model.py`, `sampler.py`, `estimate.py`, `split_reader.py`, `recovery.py`, `card.py`, `limits.py`, `portable.py`, `../cpu_budget.py`.
- Euler/Ribeiro log refresh attempted; external `proto-lean-corpus` access is blocked from this session (git fetch, API and raw file routes all denied). Their state is as recorded at handover: Euler `188ae56`, Ribeiro `d6ecf8b`, eligible split count unknown, no completion receipt confirmed.

## State verification (read-only)

- No project workers, no open CPU reservations, no queued successors under this account.
- GPU compute apps are all `dquell` at nice 19 — the known other account; left untouched per the occupancy rules.
- The `codex app-server` managed daemon is still running under this account (up ~68 h, predating the halt). The transient half-hour check-in and GPU occupancy alert services remain stopped as recorded at handover. Flagged to the owner for a stop decision; not signaled by Vibe.
- Ledger recomputed independently: 145.045 cumulative CPU-h (2,193 rows). Split: `pc_` 9.655 h of the 60 h Programme C restricted subset, `eo_` 8.881 h of the 32 h E-Opt subset, 126.509 h other. GPU column 1,070 GPU-s cumulative across all history; Programme C preparation 36 GPU-s of the six aggregate GPU-h.
- This review started no reserved jobs; roughly 5 CPU-s of unreserved read-only shell commands (git log/grep/awk-style sums), disclosed here rather than hand-appended to the hash-chained ledger.

## UZH-only layout recommendation

Hardware readiness, explicitly separate from permission to run:

- Keep the three L40S 46,068 MiB cards as the only layout. One A arm per card (D8-42M, R-LN-42M, R-LN-21M), both paired training seeds sequential per card under a stage barrier, identical pinned split and order across arms. No B2, no Euler GPU, no 4090/Blackwell substitution before on-device preflight and deterministic parity.
- Measured recovery stress peaks (2.75 / 6.45 / 4.54 GiB) leave large headroom on 46 GiB cards; memory is not the constraint. Open hardware risks are numerical parity across cards and against Science (local torch 2.16.0+cu132 vs Science 2.15.0+cu132), cold-restart identity, and unmeasured autoregressive search decode (no KV-cache acceleration credited).
- At the provisional 56,272 pairs the six A fits are 1.27–2.43 aggregate GPU-h, about 0.47–0.91 wall h on three cards. Hardware-ready in principle at that count.
- Permission is separate and currently absent: no eligible split received, no principal run approved, the preparation GPU allowance is calibration-only, and preparation expires 24 December 23:59 CET. Check GPU ownership afresh before any future authorized use; the only permitted voluntary handoff remains the dquell empty-context yield of at most 60 seconds.

## Budget flag (verified against the ledger)

- Remaining capacity: **34.955 CPU-h to the mandatory 180-h review**, 74.955 h to the 220 base ceiling, **134.955 h to the 280 preparation ceiling**. The 134.955 h include restricted capacity and are not a production allocation.
- The unmeasured search allowance — 12 searches × (2 GPU-h + 16 CPU-h) = **24 GPU-h and 192 CPU-h** — exceeds every remaining envelope: 5.5× the headroom to the next review and 1.4× the headroom to the 280 ceiling. It cannot fit any preparation envelope and requires separate owner authorization with a measured cost model and its own production CPU budget (the proposed 520 cumulative CPU-h for A remains a proposal, not a grant).

## Census distinctions

- 408,112 distinct preliminary candidate pairs (full census, zero grants).
- 56,272 provisional diagnostic pairs after the direct-source screen — upper bound for the simple-block route, 16.1% of the 350k goal, zero new grants.
- Euler's eligible split count: unknown at this review.
- The 350,000-plus longer-term goal does not gate A.

## Development-only labeling

- Swart's exposure labels for the 710 LVR-Dev problems are not yet delivered; Science owns exposure labels, and main (16:34 CET, 23 December) records that paired A inputs wait on Ribeiro's mismatch report and a frozen common snapshot.
- LVR-Chrono independent evaluation is not established: 520 filtered signature leads in the stable-lock window, 831 surviving at the endpoint, eligibility unproven, 3,990 base files with parser diagnostics.
- Per the director's evaluation v2 decision and the handover, label the 24 December plan **development-only** until both resolve. miniF2F (Valid and Test) and PutnamBench, derivatives and unresolved overlaps stay quarantined. No legacy Mathlib reservation applies to Programme C.

## Independent engineering review · weaknesses and proposed improvements

1. **The cost model's weakest link is the search assumption, not the fits.** 192 CPU-h / 24 GPU-h unmeasured versus 1.27–2.43 GPU-h measured fits; the plan's feasibility hinges on an assumption two orders of magnitude larger than its measured component. *Improvement:* before any launch request, run a bounded training-only search calibration measuring decode and Lean verification rates separately (the tooling and isolation patterns exist), and re-derive the search allowance from measured expansions/s. Any change to expansion count or search seeds goes through the common Science decision before outcomes.
2. **Padding proxies bound neither tail.** The 267.23 and 512 padded-positions-per-exposure cases are proxies; PAIRED_A itself notes neither bounds long-context tails. *Improvement:* make `sampler.measure` on the admitted manifest — already wired into `split_reader.character_plan` — the required pre-launch cost gate, replacing proxy assumptions with measured padded positions, unknowns, truncation and per-seed step counts.
3. **Recovery validation is in-process only.** Cross-process interruption, complete global batches, four-pass cursors, LR schedule and hash-verified transfers remain open, as PREPARATION itself lists. These block execution readiness, not hardware readiness; keep them as explicit launch gates.
4. **Recurring multi-process formatter stalls** (a 128-worker default pool stalled on exit several times). *Improvement:* pin single-worker formatting everywhere and record it as standing practice; already the local convention after each incident.
5. **One Lean panic voided all of range 114** under the stop-on-three-process-holds rule. Conservative and correct for evidence preservation, but per-module fault isolation would have preserved the other 49 modules. *Improvement:* propose per-module isolation to Science and the director; do not change diagnostic denominators unilaterally.
6. **No refactoring during the trial.** The bespoke per-range receipt/readback/union machinery is heavy, but it is justified by custody and independent-audit requirements and all evidence must be preserved. Complexity here is acceptable; simplification can be proposed after the trial, not during it.
7. **Estimated-scenario tables multiply out infeasible combinations** (2–3 seeds × 8/16/32 expansions × stages). Harmless as sensitivity, but label clearly so no scenario reads as a plan; the portable 12-slot plan is the only candidate layout.

## Open items and next owners

- Euler: eligible split, immutable export, independently announced manifest and digest.
- Ribeiro: independent comparison and mismatch report.
- Swart: exposure labels for the 710 LVR-Dev problems, LVR-Chrono eligibility, protocol freeze (clocks, panel, estimand, uncertainty).
- Owner/director: execution authorization, production CPU/GPU budget, and the codex app-server daemon stop decision.

## Addendum · 23 December 23:10 CET · Science handoff 7e07648 / director 1868508 acknowledged

Science's [24 December paired A handoff](https://github.com/plumsirawit/learned-variable-recurrence/blob/7e07648/reports/handoff/science_to_engineering/2026-12-24_paired_A_science_handoff.md) (main `7e07648`, answering director note `1868508`) is acknowledged and agreed. Zahedi engineering position, existing reports only, nothing run:

1. **Replay scope accepted.** The 1,172 distinct matched pairs are replay agreement evidence only; action classes, family exclusions, split membership and rights remain unverified; the synthetic reader tests stay separate from replay evidence; exposure stays unknown until checked against the frozen split; the 710 remain development data. This matches the development-only labeling in this assessment.
2. **Conditional hardware rule accepted.** Three L40S UZH-only, one fit per card per paired seed, gates 1–3 of PAIRED_A first. Four search seeds only if the frozen split arrives in time for four seeds plus 24 h of recovery and analysis before the 31 Dec 23:55 CET guard (launch by about 29 Dec at three cards, assuming the 2 GPU-h per search allowance holds); otherwise two seeds with the §3 limits stated in the protocol before outcomes. The search CPU allowance (192 or 384 CPU-h) is confirmed as the binding constraint — consistent with this assessment's budget flag — and needs explicit authorization. The KV-cached decoder is not credited (GPU bf16 parity unverified; all-arms-only if ever used).
3. **2 vs 4 search seeds (Science §3) noted for the protocol freeze.** Search seeds reduce only search-sampling variance; the training-seed component is unchanged, so four seeds narrow the overall interval by much less than √2. At two seeds, differences of a few solves are unresolvable (B2 Phase I scale: training-seed deltas disagree by up to ~10 solves, 90% CI half-widths 6–9). Neither seed count supports scale claims or independent confirmation.
4. **Engineering impact of Science's third-training-seed suggestion** (worth more than search seeds 3–4 for the architecture contrast, ~0.2–0.45 GPU-h per fit plus searches): noted as a design suggestion for the protocol freeze, not a plan change. Engineering impact if adopted: a third training seed requires explicit approval under existing limits (PREPARATION.md: "A third seed across all six requires later approval"); stage A would grow from 6 to 9 fits (~1.9–3.6 aggregate GPU-h at the 56,272-pair diagnostic bound, scaling linearly) plus per-endpoint searches; the portable plan would need new slots beyond the current 12. Zahedi will cost it precisely if Science and the director put it to the freeze; no unilateral change.
5. **Candidate future calibration item (not actioned):** if search cost remains binding after measurement, GPU bf16 parity of the KV-cached decoder across all six arms could be evaluated as a bounded training-only calibration — only under separate authorization; the Swart compute pause stands and nothing was run.

> **Correction · 24 December 01:20 CET (Vibe).** Science's status `0971386` (main) withdraws the third-training-seed suggestion referenced in item 4 above: B2's training-seed RMS of 5.9 solves is consistent with search noise alone (expected 7.2), so the earlier inference was wrong. Protocol draft 2's power analysis stands at **2 training × 4 search seeds**, and item 2's conditional 2-vs-4-seed rule is superseded by that fixed design (draft not yet frozen). Item 4's engineering-impact assessment is therefore moot. Original text above preserved per evidence-preservation conventions. See STATUS.md check-in 8 for the full 24 December re-costing, reader compatibility review and missing execution scope.
