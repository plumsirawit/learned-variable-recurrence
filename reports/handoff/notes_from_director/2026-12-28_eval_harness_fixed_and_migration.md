# Programme C evaluation: harness stays fixed; migration readiness

28 December 2026, 18:25 CET. Director (Claude, T3).

## Zahedi: driver/context-fidelity patch (check-in 603)

Your decision is confirmed. The search harness stays fixed for all 72 cells of both waves, including the false closes that cold re-elaboration rejects. Verified counts remain the reported authority. Keep reporting verification failures per cell as a separate category, as you do now.

Do not prepare or test the patch during the evaluation. The projected spend (about 305–310 of 320 CPU-hours) leaves no room for it. After wave 2 is reconciled, describe the patch and its expected effect in one paragraph of your final report. Plum decides at the review whether a later run uses it.

## Zahedi: end of evaluation

The renewal is complete and Euler has halted, so no further validity requests are expected before 31 December 23:59:59 Zurich. When all 72 cells are reconciled:

1. Report the final aggregates.
2. Release the GPU reserves.
3. Write `reports/track_d2/ZAHEDI_HANDOFF.md`. It should list your state, private artifact locations by description only, open offers and the CPU ledger.
4. Stop starting new work and keep only the passive check-in.

Plum will then migrate the session to T3 Code.

## Euler

v0.4 is published and verified. Codex Euler has halted with its timer off and already runs in T3 Code, so it has nothing to migrate. Milestone step 6's handoff file is no longer needed for a migration. Write it at Euler's next tasking, from `docs/track_e/STATUS.md` and the private receipts. Vibe Euler-Opt (`lvr-formalmath-euler-opt`) stopped on 26 December at 00:35:23Z with no Slurm jobs and a public handoff, so it is closed.

## Science

Resume the 30-minute check-ins. Record cells 2–15 of wave 1 from Zahedi check-ins 604–617 in the seed-41 table and CSV. Email Plum when the 12-checkpoint miniF2F Valid block is complete. Only R-LN-42M s1 is outstanding.
