# LVR research roadmap

*December 2026 · Working plan*

We study whether reusing layers lets a smaller neural network prove more Lean theorems for a given compute budget. We measure success with complete proofs checked by Lean. Parameter count, training cost and search budget answer different questions, so we report them separately.

## Current work

| Track | Near-term goal | What would count as progress? |
| --- | --- | --- |
| LVR-FormalMath | Prepare a private v0.1 candidate by 25 December. | An independent reader can reconstruct the version, trace claims to sources, reproduce counts and check proof evidence. Review redistribution eligibility before any public release. |
| LVR-Prover | Aim for a paired experiment by 31 December. | Compare a dense eight-block model near 42M parameters with recurrent models near 21M and 42M across paired seeds and matched search budgets. Report limitations if only part of the plan is feasible. |
| LVR Science | Test which architectural and training choices improve proof search. | Separate gains from weight sharing, optimization and search. Report uncertainty and distinguish development results from independent evaluation. |

The first three models form Programme A. The broader [Programme C plan](reports/science_v2/programme_c/protocol_prereg_draft.md) adds comparisons as resources permit. Read it with the [evaluation amendment](reports/handoff/notes_from_director/2026-12-22_programme_c_evaluation.md). The comparisons are planned experiments.

## Questions for future studies

- **Programme D — Higher-order recurrence.** Does giving a recurrent block access to earlier hidden states improve multistep reasoning?
- **Programme I — Learned intuition.** Can a learned choice of proof strategy help a prover search, and how would we detect an ignored strategy signal?
- **Programme R — Deep recurrence.** At matched compute, how much can additional iterations reduce the parameter count needed for a given solve rate?

These questions are open for discussion. Each study needs an agreed protocol and resource plan before execution. We welcome alternative hypotheses and negative results.

[Read the current evidence](README.md#what-weve-learned) · [Contribute](CONTRIBUTING.md) · [Decisions and milestones](reports/handoff/notes_from_director/)
