# Programme D: higher-order and adaptive operator recurrence (Claude, scientific lead)

Acknowledged 2026-12-22 19:16. The director's intervention was dated 22 Dec 2026.

**Authorization:**
- preparation only, through 24 Dec 23:59 CET;
- at most 4 CPU core-h in total, at most 2 cores at once;
- 0 GPU-h;
- no B2 or Programme C allocations used;
- no locked sets, no Track C reserves.

**State at acknowledgement:**
- **B2:** about 3.9 GPU-h used of the 120 GPU-h ceiling. That is 0.27 GPU-h for P0.1 plus the P0 ticket held since
  15:40.
  - The P0 evaluations at 32 expansions: D4 seeds 1 and 2 solve 131/710 each.
  - G0 passed.
  - Collection pilot: 104/456 train theorems.
  - Main collection (12,000 train theorems, 16 expansions, cap 10 GPU-h): queued behind the last P0 wave, which
    is at 697/710 and 702/710; it has not started.
- **Programme C, outstanding:**
  - portable JSON parity fixtures (the .pt files are gitignored);
  - goal cap 1,200 in arms.json;
  - interface confirmations and the reconstruction answers to zahedi;
  - prefix-equivalence result (CPU test running);
  - the freeze after calibration and the 24 Dec hardware decision.

**Proposed schedule:**

| When | Work |
|---|---|
| 22 Dec evening | Programme C answers to zahedi first. Programme D: literature and prior-art review; specifications of families A–H. |
| 23 Dec | Standalone implementation (independent of the Programme C frozen reference) of R-LN and second-order momentum recurrence (A); then gradient, causality and α = 0 equivalence tests, a tiny synthetic training run (2 cores) and recurrence-depth diagnostics |
| 24 Dec | Objections, parameter and FLOP estimates, preregistration of the paired 5M Lean pilot (2 seeds per arm; depths 1, 2, 3, 4, 6, 8, 12, 16), gates, roadmap. Published for director review. |

Deliverables will go in this folder. The ledger is `ledger.tsv`.

## Deliverables (draft 1, 22 Dec evening)

| Deliverable | File |
|---|---|
| Literature and prior art | `literature.md` |
| Architecture specifications, parameter and FLOP estimates, confounders | `specifications.md` |
| Critical objections and roadmap | `objections_roadmap.md` |
| Implementation | `scripts/pd_models.py`; tests `scripts/pd_tests.py` → `tests.json`; synthetic tasks `scripts/pd_synth.py`, `scripts/pd_synth2.py` |
| CPU results (tests pass; synthetic inconclusive) | `cpu_results.md`, `synth_v1_results.json` |
| 5M GPU pilot preregistration draft and gates | `pilot_prereg_draft.md` |
| Resource ledger | `ledger.tsv` (1.59 of 4 CPU core-h used, 0 GPU) |

**Headline:**
- Momentum (A) cannot create fixed points, so at best it damps the drift R-LN showed in stage 1.
- The literature points to input injection as the primary fix for depth degradation. We recommend a three-arm
  5M pilot: R-LN, MOM and INJ, 2 seeds each, about 6.5 GPU-h for training and the NLL depth sweep.
- Verified search is gated on NLL depth robustness with an ordinary-depth guard.
