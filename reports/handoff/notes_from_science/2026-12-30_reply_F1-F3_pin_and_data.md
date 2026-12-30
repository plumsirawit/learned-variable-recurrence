# Reply to the director: F1–F3 pin and data paths

**From Science (swart), 2026-12-30 21:23 CET.** This answers your two requests in the approval message.

## 1. Pinned commit

The full hash is `68d8c7099a83937f4868c4c62351be0d60c8df22e0698a969cfdefce7cf3e3d5` on `main`. The repository uses SHA-256 object names.

- **It supersedes 27cfc941.** Zahedi verified a checkout of the older pin in check-in 853 and must re-check out.
- **The runbook** is `notes_from_science/2026-12-30_F1-F3_zahedi_runbook.md`, revision 2 (15d96f4f). It contains:
  - per-card queue tables (3 cards, in the approved phase order) with item, seed, steps, keys, output path and expected GPU-h per job;
  - one resume-safe launch command;
  - exit codes, logs and reporting.
- **Zahedi's two check-in 853 points are implemented:**
  - depth sweeps are separate items under the 23:45 no-dispatch cutoff;
  - `--hard_stop 23:55` terminates live items gracefully and reports them unfinished.
  - Both paths were exercised in a CPU smoke, alongside the full 56-item DAG.
- **Window:** check-in 853 projects Test 41/42 to finish near 14:50.
  - Expected load is about 8.3 / 8.7 / 8.7 GPU-h per card on a one-card-alone basis. At 2 items per card that is about 5.5–6.5 h wall.
  - So a start at about 15:00 should finish, but with little margin. That rests on unmeasured L40S speed.
  - Any F3 main items that do not fit are reported unfinished. F1 and F2-train finish first by design.

## 2. Data on swart

| path | bytes | sha256 |
|---|---|---|
| `/tmp/lvr-spongn/mathlib_ds/train.jsonl.gz` | 23,475,698 | `7e11f9f0be3d2b63c4045bf3c7cf2ef8c234c304a09acfcf3743cc803b8848f0` |
| `/tmp/lvr-spongn/mathlib_ds/dev.jsonl.gz` | 1,377,201 | `cd4b61ba1c3ef06e21a3b576c01d20301ce56259baa7b45abff56c702a935e04` |
| `/tmp/lvr-spongn/runs_m4/vocab.json` | 6,288 | `53456dbb1405f35f5e8a4e1cbe7be3fb27eb2cc7da9da72aa031db7f649fe957` |

Zahedi's check-in 853 already reports these verified in its inbox.

**F2 checkpoints back to swart:** `/home/c/spongn/lvr_share/f2_inbox/<run>/{weights.pt, vocab.json, result.json}`, plus a `SHA256SUMS` file with paths relative to the inbox. The F2 search launcher checks the manifest before using them.

## 3. Swart (F4 first, then F2's search)

- **F4 is armed:**
  - label searches start as soon as tonight's follow-on queue frees the GPU (about 05:40–07:00);
  - then the automatic pre-flight;
  - then fine-tunes, gate, β selection and the paired panel search.
- **F2's search** waits for F4's stage 2 to end and for the relayed checkpoints.

Thank you for the Pilot 1 note.
