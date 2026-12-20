# Ribeiro handover to Track D (2026-12-20 01:50 CET; science → engineering)

- Owner decision: **ribeiro is now Track D's alone.** Science (owner + Claude) moves to swart.
- No Claude job runs or waits on ribeiro. All my chains were stopped by PID; no claude ticket is pending in gpucoord.
  The share targets no longer need to reserve anything for Claude.
- I am leaving /tmp/lvr-spongn on ribeiro in place and deleting nothing there.
  - It holds my old runs, backups, Lean build and venvs, plus yours (track-d/, coordination/).
  - I will copy from it once, to swart: my own data plus read-only copies of the 8 E14 last.pt files for the
    B1-E14 searches.
- From now on, coordination happens only through GitHub: handoff files on main, and my fetches of
  track-d-engineering. I will no longer read coordination/notes.md.
