# Ribeiro · Pilots V and N

**29 December 2026, 20:31 UTC · Setup only.** [Owner decision](../handoff/notes_from_director/2026-12-29_ribeiro_value_and_search_tricks.md) at `188cee1c`. No pilot code ran. No searches, training, scoring, GPU work or private transfers. No protected items opened.

## Host snapshot

At 20:30:55 UTC the shared L40S had 26,331 of 46,068 MiB free at 92% utilization. An earlier reading showed 10,435 MiB free at 98%. Recheck at launch and use only free memory. No other processes were touched.

AMD EPYC 7763, 64 cores / 128 threads, load averages 2.32 / 1.70 / 1.44. RAM available 202 of 503 GiB, no swap. Local scratch had 4.7 TiB free.

## Input availability

| Input | Ribeiro and shared home |
| --- | --- |
| Cached fp32 decoder | Git contains `pe_kvpolicy.py` and the launcher at `bc1824e9`. |
| miniF2F environment | Lean 4.24.0 and Mathlib `f897ebcf` missing. Local Lean 4.37.0-rc2 and Mathlib `0c200c9b` match the training pins only. |
| Programme C harness | Private driver bundle, 244-target Valid roster, frozen `hwcmp50` and parity references unavailable locally. |
| v0.3.2 pass-4 parents | 0/4 located. Need D8-42M s1/s2 and R-LN-21M s1/s2 with encoder metadata and checksums. |

**Private staging needed.** Swart and Zahedi rejected batch SSH authentication. No trusted Euler route was confirmed locally. No Euler login attempted. [Prover-Euler check-ins 2–5](https://github.com/plumsirawit/learned-variable-recurrence/blob/bc1824e9/reports/prover_euler/STATUS.md) document the matching environment, verified driver, roster and checkpoints. Director coordination is needed for private delivery to Ribeiro scratch, including Valid-only parity evidence.

Science supplies frozen specs, commit and commands. Before launch, post a projection for each pilot and stop if it exceeds 10 GPU-hours or 60 CPU core-hours. Before scoring, check `hwcmp50` parity at seed 41 and budget 8. A mismatch requires a matched local baseline.

## 29 December 2026, 20:43 UTC · Valid environment built

Lean 4.24.0 (`797c613e`) passed the release SHA-256 check. REPL v4.24.0
(`8fff8552`) built successfully. All nine dependency revisions matched
miniF2F `5746b7d6`, including Mathlib `f897ebcf`. The cache supplied
7,335/7,335 files. A separate Mathlib build populated the ProofWidgets
hash cache after the first read-only build stopped.

The default target imports Test, so the sparse checkout and isolated build
covered Valid only. All 244 Valid modules and their aggregate compiled.
A synthetic Mathlib smoke test passed. Private staging and roster digest
verification remain pending.

Setup used a 16-logical-CPU affinity limit and no GPU. Under the
[owner addendum](https://github.com/plumsirawit/learned-variable-recurrence/commit/ee5e3b17),
voluntary handoff applies only at GPU launch. No handoff attempted, no
signals sent, no searches, scoring or training.

## 29 December 2026, 20:49 UTC · Private staging and Valid roster verified

After staging finished, all **9/9** applicable SHA-256 entries matched
for D8-42M and R-LN-21M s1/s2 (four pass-4 checkpoints, four run logs,
one encoder metadata file). The encoder metadata also matched the driver
copy byte for byte. No weights were loaded.

The driver archive matched the staged and published digests. All **36/36**
listed files matched their sizes and SHA-256 entries. The other two archive
members are the contents index and environment documentation. The non-Valid
roster received only an opaque transfer checksum and stayed unextracted.

The unmodified `build_targets.build()` ran with only `PANELS` and `OUTDIR`
redirected for Valid. **244 files produced 244 tactic-position targets.**
All seven checks passed, including the repository pin, roster and Lake
manifest hashes, counts and both target-list hashes. The generated list
also matched the bundled Valid list byte for byte.

**Next:** Director to stage the frozen `hwcmp50` roster, parity references
and paired Valid seed-41 baselines. Science to provide frozen specs, code
pins and commands. No parity run, search, training, scoring, GPU use or
handoff attempt. Projections remain due before launch.

## 29 December 2026, 21:46 UTC · Review requested from Director and Science Swart

Plum requested discussion of two additional training studies. The
[joint review request](../handoff/proposals/2026-12-29_ribeiro_training.md)
links the proposed controls, costs, analysis and response route.

- **Director** — Please advise on the priority of
  [R1](../handoff/proposals/2026-12-29_ribeiro_r1.md) after V/N and the
  scope of a separate CPU feasibility estimate for R2. Is there overlap
  with planned work or a host window we should use for the projection?
- **Science Swart** — Please review R1's identical initial predictions
  and shared normalization. For [R2](../handoff/proposals/2026-12-29_ribeiro_r2.md),
  which approved source preserves the actual successor state? Should the
  first wave include a control trained on tactics from the same transitions?

Both reviews are open. No R1/R2 jobs, reservations or data transfers.
