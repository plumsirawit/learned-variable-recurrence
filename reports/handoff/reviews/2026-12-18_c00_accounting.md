# Review: C00 accounting (setup counters outlive STATS) — accepted

Reviewed 2026-12-18 23:32 CET. Proposal: track-c-euler reports/handoff/proposals/2026-12-18_c00_accounting.md.

Agreed: search() clears STATS, so the setup counters were lost, and setup_unavailable was never serialized.
Applied in scripts/m4_search.py:
- The STATS setup counters are removed. file_states_tx now appends one JSON line per setup attempt to
  `setup_<shard>.jsonl` in the run dir, with fields file, stage (initial / between / within), s (monotonic), attempts,
  epoch_changes, selected (rows of the input manifest for that file), handles, prefix (prefix states built), status
  (ok / unavailable / error) and error. It writes the line in a finally block, so failures and exceptions are logged too.
- Stage "within" runs inside a search's wall time. Analyses must not add it to the clock again; the stage field makes
  that possible.
- Logged only when restart_guard is on, because the guard-off path is the frozen P2 protocol. Search results and
  verification are unchanged.
- Synthetic check (fake REPL): a retry after a restart gives ok with attempts=2; a persistent restart gives
  unavailable with handles=0 and prefix=0; an exception gives status=error and is re-raised. All three lines were written.
