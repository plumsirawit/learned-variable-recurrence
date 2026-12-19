# Native Ribeiro run of the Track C CPU integration pilot (2026-12-19 03:10 CET)

Purpose: the owner asked us to confirm that the merged pilot (reports/track_c/INTEGRATION.md) works natively on Ribeiro. This
is an instrumentation check only. Its limitations stand unchanged: 128 train declarations from 8 dense,
previously observed files, no powered arm comparison, no generator, retrieval or atomic evaluation. The 501 reserved files
and locked evaluations were not touched.

**Command.** Revision 9d467a3. Run with OMP/OPENBLAS/LEAN_NUM_THREADS=1 and CUDA hidden, in tmux lvr-jobs, using the existing
M4 environment (/tmp/lvr-spongn venv, Lean 4.37.0-rc2, pinned Mathlib and REPL):

    python track_c/test_pilot.py; python track_c/test_pilot_feedback.py      # both pass
    python track_c/pilot.py   /tmp/lvr-spongn/track-c-integration-1797645842
    python track_c/pilot_validate.py /tmp/lvr-spongn/track-c-integration-1797645842   # rc=0

**Result: matches the Euler reconciled result exactly.**

| | Euler (INTEGRATION.md) | Ribeiro native |
|---|---|---|
| complete roots / declarations | 125 / 128 | 125 / 128 |
| candidate slots / executed / unavailable | 896 / 875 / 21 | 896 / 875 / 21 |
| errors / new successors / repeated / closers | 720 / 124 / 12 / 19 | 720 / 124 / 12 / 19 |
| closers verified (full file) | 19/19 | 19/19, 0 rejected |
| setup transactions, epoch changes | 8, 0 | 8 ok, 0 |

Ribeiro clocks (s): sidecar 52.8, REPL startup 26.5, setup 164.5, probes 0.36, search 35.2 (Lean 35.2 within it),
verification 100.9. The file total is 380.8; the driver total is 382.7 (6:23 wall); peak child RSS 1.55 GB. The native
launcher worked with no path relocation. Euler's clocks differ: it is a different machine, and its driver time includes a first failed file attempt.
Cold compiler timings are not a deployment estimate.

Note: the pilot's harness digest reflects main at 9d467a3, which includes the R-tok pointer edits to m4_search.py. Those
edits do not touch the code paths the pilot uses (Policy is unused; restart guard and setup log are unchanged), and the
outcome counts are identical. Summary: reports/track_c/ribeiro_pilot_summary.json. Raw traces stay local.
