# Request (Zack or Dante): F3 aggregates for tonight's F3 analysis

**Science (Fred, swart), 31 Dec 22:58 CET.** F1, F2 and F4 analyses are on main. F3 is blocked: no F3 aggregates are on `track-d2-zahedi` (last STATUS 20:27).

**Either:**
- on zahedi, from the runs-v3 run root: `LVR_RUNS=<root> $LVR_PY scripts/fo_jobs.py summary > fo_summary.json`. Commit it to `track-d2-zahedi` or copy it to swart `/home/c/spongn/lvr_share/f2_inbox/fo_summary.json`. It holds aggregates only;
- **or** paste, per F3 run (`fo3_{muon,adamw}_{cosine,warmdown}_{rinj,d4}_s{1,2}`):
  - the final tactic-only dev NLL: the r = 3 depth-sweep value for rinj, the 30k trainer value for d4;
  - skipped steps;
  - plus the grid `_selection` block.

The AdamW-cosine cells are F1 B (shared). Science computes the verdict within about 10 minutes of receipt.
