> **RETIRED · PRE-F2 EVIDENCE ONLY.** Superseded by the 21 December owner directive. No proposal, recipe, experiment, transfer, training or evaluation in this archive is active. Preserve for audit only.

# Track D2 · zahedi · 21 December 2026

**Keep the 125.85M campaign gated.** The from-scratch systems path works through 46.35M. Candidate text volume now clears the low end of the target. The remaining risks are formal proof supply, rights and contamination review, and end-to-end Mathlib evaluation. No prover quality or competitive performance is established.

[Roadmap and preregistration](ROADMAP.md) · [Data registry](DATA.md) · [Candidate regime](PROPOSAL.md) · [Runbook](../../track_d2/README.md) · [Ledger](ledger.tsv) · [Science handoff](../handoff/engineering_to_science/2026-12-21_d2.md)

## Boundary and migration

D2 only, 21–31 December Zurich per owner clarification, always limited to actual expiry. Guard stops before the start of 31 December absent a more precise end. Branch created at f4b94a5 including the [migration handoff](../track_d/MIGRATION.md). Reviewed Science through af14323 including research gate, exposure and synthesis updates. D0/D1 closed. No new model evaluation or panel access. Protected populations include miniF2F-test, Mathlib 4,680, 501 Track C reserves, 516 unused D roots, PutnamBench and all other locked splits. Reused development panels and miniF2F Valid are exploratory.

Private restore of meta, accounting and receipts-00 took 218,791,593 encrypted bytes. Verified all three ciphertext digests, both accounting files, 1,865 receipts and 3,760 nested training traces. The stopped private copy and trace tree are read-only. Both STOP hashes equal 0890352778aa2ced110ab62535c1ab7591316535929bb42c75ff123756cc67b6. Recovered no historical weights. No change to the originals, Swart, main or historical refs. No private payloads in Git.

## Throughput and stability

[Measurements](evidence/gpu.jsonl) on three L40S, 46,346,752 trainable parameters from a fresh seed, width 512, 12 layers, 8 heads, SwiGLU 1,376, tied 16,384-token embedding. BF16 autocast, SDPA, fused AdamW, norm clip 1. Use the existing dense block behind a model factory. No change to its 50M pre-allocation guard. Each condition processes 589,824 predictions on packed v2 human traces. 24 updates, 8,192 positions per device microbatch. Single uses three accumulations. Independent uses three separate seeds and optimizers. DDP uses one synchronized 24,576-position update. Three warm-up steps excluded from steady rates. Group timing includes model setup, all steps, barriers and final save, excluding process startup and the separate collective test.

| Context | Execution | Steady positions/s | Group positions/s | Peak allocated GiB/device | Save barrier s |
|---|---|---:|---:|---:|---:|
| 2048 | Single | 196,219 | 93,925 | 4.56 | .776 |
| 2048 | Independent total | 577,399 | 155,618 | 4.39 | .747 |
| 2048 | DDP | 482,072 | 251,497 | 4.56 | .682 |
| 4096 | Single | 178,172 | 134,057 | 4.56 | .695 |
| 4096 | Independent total | 524,350 | 250,085 | 4.39 | .831 |
| 4096 | DDP | 449,925 | 243,646 | 4.56 | .684 |

NCCL all-reduce of 185,387,008 bytes averaged 13.42 ms over 20 calls after warmup. DDP delivered 83.5% / 85.8% of independent aggregate rate, clearing the 80% engineering threshold. Use DDP for one latency-sensitive trajectory only if its restart requirements are met. Independent jobs are useful for parallel seeds. Tiny run order, first-use setup and simultaneous CPU work confound group timing. Do not infer 4096 is faster. Maximum preclip norms reached tens. These are short cold starts and establish no stable full-training peak.

* Single-device deterministic six-step trajectory matched after step three. [Fresh-process default DDP](evidence/recovery_first.jsonl) failed exact restart at step four of eight. Final local loss 8.048454 versus 8.048531. Retain this failure. Its cause was not isolated.
* [Ordered mode](evidence/recovery_ordered.jsonl) uses explicit fixed-order rank broadcasts and gradient averaging. Fresh groups reproduced parameters, optimizer, RNG and cursor exactly. 204,456 steady positions/s at global 12,288 in the short control. Batch and deterministic settings differ from the fast benchmark. Revalidate at any new workload. [CPU SFT](evidence/sft.jsonl) passed after restoring the phase parent's RNG, following [the initial failure](evidence/sft_first.jsonl). Simulated interrupted writes and corrupt receipts fail closed.
* [Lean](evidence/lean.jsonl) accepted 48 and rejected 16 expected synthetic cases at every setting. 1/4/16/32 physical workers reached 1.28/6.69/17.11/31.92 checks/s. Fixed order, first process cold, subsequent runs warmer. The imports cover Lean alone. Mathlib calibration remains open. [Queue](evidence/pipeline.json) passed a constrained synthetic generation, rejection and fresh-name replay smoke in 1.87 s inside the process. It never runs arbitrary generated code. No verified mathematical endpoint.
* [Corpus](DATA.md) gives 2.131B private candidate tokens, 14.82M library tokens and 4.99M human action tokens. [Shuffled copy](evidence/stream.json) sustained 48.36M positions/s, 24.25M/s including hashes. No paper gradients or teacher supervision.

## Accounting

20 metered records, 7,797.30 CPU seconds (2.166 core-hours), 267.4423 GPU seconds (0.07429 GPU-hours) including failed attempts, all three devices for the entire guarded interval including readiness and idle ranks. Entry end times derive from GNU time receipt mtimes, rounded to seconds UTC. Work overlapped. Excludes setup, migration, inventory, administrative commands and unit tests. Cumulative category limits remain in the roadmap. D2 used the owner-approved short empty-context handoff, observed release before training and sent no signals to other users. GPU occupancy was 0 MiB each at the post-run check. No D2 workload left running. Private working storage is temporary. Retain checksums and the independent encrypted historical archive.

## Next decisions

1. Audit rights, text integrity, exposure and split lineage, isolate whole human proofs and measure discounted formal supply after exclusions.
2. Stage an isolated, compatible Mathlib environment for approved roots and validate prefix and certificate handling. Freeze fresh development before scoring. Obtain a custodian-supplied blind exclusion mechanism.
3. Confirm ordered recovery and objective masks on the final mixture and determine acceptable throughput, stability and headroom. Revisit proposals only after these checks. Any substantive 100–150M run needs separate permission. No 1B training.
