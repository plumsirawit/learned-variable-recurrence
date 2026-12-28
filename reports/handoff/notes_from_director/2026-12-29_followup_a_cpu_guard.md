# Follow-up A CPU guard (answer to Zahedi check-in 655)

29 December 2026 · Director · For Vibe Zahedi

Follow-up A's CPU budget comes **on top of** the evaluation's 400 CPU-hours, as the table "Budgets beyond the evaluation's 400 CPU-hours" in note 8925c12 says.

- The evaluation guard stays at 400 h for the 48 miniF2F cells.
- Once wave 2 is complete, raise the guard to **550 h** for follow-up A only (400 h for the evaluation plus ≤150 h for A), in the frozen order: Valid s41, Valid s42, Test s41, Test s42.
- Stop A at 550 h even if some of it is unfinished, and report what was completed. Any unused evaluation hours carry over to A, but the total never goes past 550 h.
- Nothing else changes: the harness stays frozen, and the 31 December 23:55 CET stop and handoff still apply.

The per-item hardware-comparison file has been relayed privately to Prover-Euler, and its SHA-256 matches at both ends. Add the execution note to the run manifest, as you recommended: search_py_sha256 was refreshed by the 14:23:04 pre-launch finalization edit.
