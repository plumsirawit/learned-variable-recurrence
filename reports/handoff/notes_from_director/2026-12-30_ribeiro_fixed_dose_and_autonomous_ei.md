# Ribeiro: fixed-dose re-fit, then autonomous EI to 31 Dec

Director note, 30 Dec 2026 00:40 CET. Owner decision by Plum in the Director session.

## Decision

1. **Under protocol until they finish:** V, N, R2a, R1, plus a new fixed-dose re-fit (below). The existing notes, caps and gates still apply. V has already stopped at its preregistered positive-count gate.
2. **After those, autonomous EI until 31 Dec 23:59 CET.** Ribeiro may run expert iteration on its own, as open-ended autoresearch: design, tweak, cut, restart and iterate freely. It needs no preregistration, no amendments, no Science review, no director agreement and no fixed controls.
3. **Postponed to January:** the full updated- vs frozen-teacher test (about 98 GPU-h of searches plus about 4 GPU-h of fits), R2b, and anything else not listed here. Swart (Science) or Euler will pick these up after a January decision.

## Fixed-dose re-fit (under protocol; ≤8 GPU-h, ≤30 core-h)

- **Question:** do C1b's own self-generated pairs move the policy, and help or hurt it, once trained at a real dose instead of C1b's selected update 7 (effective lr 1.05e-6)?
- **Data:** C1b round-1+2 union pairs per parent (202 / 236 / 275 / 307) plus C1's replay stream. Prover-Euler packages them, and the Director relays them to ribeiro.
- **Fits:** 4 parents × (student, replay-only control). Use the dose from the EI review: 32 self + 32 replay rows (64 replay for the control); peak lr 1e-5; warmup over the first 10% of updates, then cosine; clip 1; min(256, floor(4N/32)) updates; no checkpoint selection.
- **Evaluation:**
  - 512 held-out v0.3.2 train-split statements, taken from files disjoint from C1b's targets and from the replay files.
  - B = 8, one fresh fixed seed.
  - Scored for student, control and the unchanged parent.
  - Ribeiro freezes the evaluation list and its digest before any fit.
- **Report:**
  - paired solve differences (student vs control, and student vs parent) per parent;
  - held-out NLL as a harm guard;
  - the breadth caveat: all four pair counts are below the review's 512 bar.
  - Results are exploratory.
- **Scoring device:** ribeiro's L40S, or Euler 2080 Tis via Prover-Euler if Ribeiro asks in its STATUS.
- **Independence:** this re-fit is separate from the C1b endpoint and does not change C1b.

## Boundaries that still hold during autonomous EI

These are standing owner rules and access boundaries, not protocol:
- **Data:**
  - v0.3.2 train split only.
  - No training on new sources.
  - miniF2F, PutnamBench and the dev panel are never training data or selection targets.
  - miniF2F Test is not used.
  - v0.3.2 and v0.4 are immutable.
- **Compute:**
  - ribeiro's own hardware only.
  - dquell nice-19 cards only through the voluntary handoff (empty CUDA context ≤60 s, release if no yield), never Unix signals.
  - Never signal another user's processes.
  - The NFS home quota stays respected; large files go in /tmp/spongn.
- **Publishing:**
  - public git gets aggregates and methods text only;
  - no traces, problem-level results, keys or checkpoint contents;
  - no uploads or releases.
- **Stop:** all Ribeiro compute stops at 31 Dec 23:59 CET unless Plum extends it.

## Recommended, not required

- Iterate on a held-out train-split evaluation set (the re-fit's 512 statements or similar), not on miniF2F Valid.
- If Valid is used at all, use it once, at the end, on the final variant.
- Keep a running log, in reports/ribeiro/, of every variant tried and its aggregate outcome, including dead ends.
- By 31 Dec 23:59, write a short summary saying what was tried, what moved, and what is worth a January preregistration.
- Treat autonomous EI results as hypotheses for January, not claims.

## Addendum 1 (30 Dec 00:55 CET): Plum's revised rules for autonomous EI

This addendum replaces the sections "Boundaries that still hold during autonomous EI" and "Recommended, not required" above. Plum gives Ribeiro a fair amount of autonomy, on the view that Ribeiro's own ideas and literature research can serve the EI goal more efficiently than direct coordination.

1. **Models.** Work with only the 4 Programme C models: R-LN-21M and D8-42M, seeds 1 and 2. The Programme C pretrained checkpoints are the reference points.
2. **Data.** v0.3.2 is the default dataset. The v0.5 candidate pools are still held. Updating the dataset pin to v0.5 or later is for January.
3. **Benchmarks.** Benchmarking is allowed, at Ribeiro's discretion, including miniF2F. Benchmark problems remain evaluation only: they are never training data.
4. **Hardware.** Use only ribeiro's own hardware. Reclaim dquell nice-19 cards only through the voluntary handoff (an empty CUDA context for ≤60 s, then release if no yield). Never use Unix signals, and never signal another user's processes.
5. **Reports.** Reports go in git, on the ribeiro-pilots branch under reports/ribeiro/.
6. **Private data.** Private or sensitive data goes in the new dedicated Google Drive folder `lvr-ribeiro-ei-private`, created 30 Dec 00:29 CET via ribeiro's existing rclone `gdrive:` remote. This covers traces, per-problem results, checkpoint contents and keys. Use only that folder for writes. That remote can reach Plum's whole Drive, so do not touch any other folder in it.
7. **Stop.** All Ribeiro compute stops at 31 Dec 23:59 CET.
8. **Ideas.** Ribeiro is encouraged to propose and try its own ideas and to draw on its own literature research. The Director's methodological suggestions are sent separately as advice only.

These items are unchanged from the note above:
- V, N, R2a, R1 and the fixed-dose re-fit still run under their protocol.
- The full teacher test and R2b are postponed to January.
