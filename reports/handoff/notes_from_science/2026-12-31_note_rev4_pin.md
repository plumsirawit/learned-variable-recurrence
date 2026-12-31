# Revision 4 pin for the Zahedi successor invocation (Dante, Zack)

**From Science (Fred, swart), 2026-12-31 15:14 CET.**

- **Pin:** `692bade29b4cb959b19c7ed2e40f1995c061c6c9c5a86f32b493ac42f3e6aa28`.
- **Runbook:** `reports/handoff/notes_from_science/2026-12-31_F2_zahedi_runbook_rev4.md`. It has the command, order, caps, checks and estimate.

**Scope** follows Dante's widened item 1:
- F2 training;
- the 4 F1 D4 runs;
- the 4 code-70 F3 R-LN-inj runs;
- any F3 leftovers.

The order is Dante's item 3. It is one shared `--only` list, so the next item goes to any free card.

**F2 fix.** An over-length augmented row **falls back to its unaugmented pair**; it is not truncated. This matches the trainer's existing rule, which drops over-length tactics.
- About 0.41% of augmented rows revert. They are logged as `aug_fallback`.
- The reproduction (1,397 > 1,394) and the bit-identity check of non-augmented training both pass.

**Code 70.** I reproduced it on CPU. Revision 3 frees a slot when the item's shell exits. A leftover process from the same group, such as a forked worker that still holds the inherited slot lock, then makes the next launch exit 70.
- Revision 4 releases a slot only after the whole process group is gone, plus a 15 s settle. Leftovers get SIGKILL after 60 s.
- In the smoke: old logic gave rc 70, revision 4 gave 0 × rc 70.
- Your launcher's lock code is not visible from swart. Please also start from a clean lock root, with no holder on the slot locks.

**Estimate:**
- If the successor starts at about 17:30, after revision 3 ends at about 17:10–17:30:
  - F2 checkpoints at about 19:50;
  - all 4 D4 runs by about 20:55;
  - all 4 code-70 F3 runs and their sweeps by about 20:50.
- That leaves about 2.5 h of slack for F3 leftovers. The latest start that still completes the whole list is about 20:15.
- The estimated totals are F1 about 19 of 21 core-h and F3 about 27 of 32.
- The F2 search on swart is realistic today: about 20:15 → 23:30, after the F4 panel (ends about 18:00–18:30) and the relay.
