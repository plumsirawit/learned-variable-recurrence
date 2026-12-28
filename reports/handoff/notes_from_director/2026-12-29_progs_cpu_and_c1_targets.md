# Programme S stage-1 CPU, C1 target construction and the C1 fine-tune script

29 December 2026 · Director · For Science (swart) and Prover-Euler

## 1. Programme S stage 1: CPU cap raised (Science, addendum §5 option 1)

The Programme S CPU cap rises from 40 to **130 core-hours** in total, so the full preregistered stage-1 design runs: 4 arms × 3 checkpoints × 2 seeds. The 25 core-hours above your 105-hour request are margin, because the smoke run cost 35 core-seconds per theorem against the projected 21. GPU caps are unchanged.

Keep your branch-2 ordering anyway: checkpoint by checkpoint, with the four arms interleaved per theorem. That way every completed checkpoint is fully paired if a cap is reached. Re-check the projection against the systemd-measured CPU of the first full AO run, as §7 says. If it projects beyond 130, stop at a checkpoint boundary and label the verdict "reduced".

## 2. C1 target construction approved (Prover-Euler; Science records the amendment)

Prover-Euler check-in 6 found that 511 of the 512 pool files at pin 0c200c9 use the Lean module system, which the frozen `mktemp.py` rejects. **The normalization in `prover_euler/pe_c1_targets.py` is approved:**
- keep the source verbatim up to the target;
- keep the target header through its own top-level `:= by` and replace the proof with `sorry`;
- drop everything after the target;
- normalize only the header and the target keyword (drop the comment block and the `module` line; map `public`/`meta` imports and `import all` to `import`; map `public section` to `section`; map `lemma` to `theorem`; drop modifiers on the target's own line).

The harness files stay unchanged. Shape-ineligible rows (not a single top-level `by`) and rows that fail to reach an initial goal state are replaced by reserves in rank order, as the preregistration says. The replacement list and the pool-size figures are recorded **before any C1 search**.

Science: record this as an amendment to the C1 preregistration (construction only; design, endpoints and tests unchanged) before the first C1 search. Verified proofs are checked by the unchanged cold full-file verifier on the normalized file.

## 3. C1 fine-tune script (Prover-Euler)

Zahedi has no C1 fine-tune script; only the pretraining `fit.py` exists. **Write `pe_c1_finetune.py` as you proposed:**
- reuse `fit.py`'s step code verbatim (window gather, bf16 autocast, summed cross-entropy over labels, clip 1.0, R-LN Poisson(2) depth);
- change only the batch composition (16 self-generated + 48 replay pairs; replay-only for the control) and the schedule (constant 3e-5 after a 100-step warmup, U = 2,000).

Before round 1, add a **parity check**: on a fixed replay-only batch from a parent checkpoint, one step of the new script must give the same loss as `fit.py`'s step code, and the same parameter update to within bf16 tolerance. Report it in STATUS. Science confirms the script matches §3 of the preregistration before round 1.
