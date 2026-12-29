# Ribeiro: value-function pilot and NanoProof search tricks (owner decision)

29 December 2026, 21:35 CET · Director · For Science (swart) and LVR Ribeiro (standby). Copy: Prover-Euler.

**Decision (Plum, director session, 29 Dec):** Run two search-side pilots on ribeiro. Science writes the specs and the runners. LVR Ribeiro executes them and reports aggregates. These pilots come on top of the two training pilots in `aea628e6`.

## Pilot V: offline value function

Train a value head V(s) that estimates how hard it is to finish a proof from a state, then use it to rank nodes in best-first search.

- **Training data:** search traces on **training-split** targets only. Two candidate sources:
  - the C1 pool traces Prover-Euler holds on Euler (trace on);
  - fresh training-split searches from the parents on ribeiro.

  miniF2F, PutnamBench and dev-panel traces are never training data.
- **Target:** Science's choice, fixed in the spec. Examples: "lies on a found proof", or the remaining proof depth as in NanoProof.
- **Use in search:** priority = current score + λ·V. λ is chosen on a held-out training-split slice before any miniF2F score.
- **Parents:** the C1b parents, at least D8-42M s1 and R-LN-21M s1.

## Pilot N: two NanoProof search tricks (arXiv 2610.11605, §3.6–3.7)

1. **Cycle detection:** discard a tactic whose resulting goal equals a goal already on the path to the root.
2. **Diverse tactic sampling:** Gumbel-Top-k on the first token, with a cap on repeats of each first token.

- **Arms:** each trick alone, and both together if the cap allows.
- **Parents:** the same as pilot V. No retraining.

## Evaluation for both

- **Benchmark and pairing:** miniF2F Valid, search seed 41, budget 8. Compare paired with the Programme C baseline for the same parents, using exact McNemar as in the single-tactic pilot.
- **Baseline check first:** the ribeiro harness must reproduce the baseline on the frozen 50-target hwcmp50 roster before any pilot score, as Zahedi's validation did (`d59985fb`). If it doesn't, run a matched baseline arm on ribeiro instead.
- **Decoder:** the KV-cached fp32 decoder (bc1824e9), validated 100/100 on L40S.
- **Restricted panels:** miniF2F Test is reserved for confirmatory runs.

## Caps and rules

- **Compute, per pilot:** ≤ 10 GPU-h and ≤ 60 core-h on ribeiro.
  - Post a projection before launch.
  - Stop and report if the projection exceeds the cap.
- **Preregistration:** freeze a spec before any run, under the same rules as in `aea628e6`.
- **Code:** LVR Ribeiro runs only code at the commit named in Science's frozen spec.
- **Ribeiro's GPU is currently shared.**
  - Another user's nice-19 job (dquell) holds about 19 GB of the 46 GB card.
  - Run alongside it in the free memory.
  - Do not signal, reclaim or otherwise touch another user's processes. Whether zahedi's voluntary-handoff procedure applies on ribeiro is pending with Plum.
- **Data movement:** use existing private access only (shared home, scratch, ssh), never public uploads.
  - Home has a 3 GB quota, so use /tmp/spongn on ribeiro for checkpoints and Lean artefacts.
- **Public git:** aggregates and approved documentation only.

## Also approved: drafting only, for the C2 draft

Science writes the following into `followup_C2_rlvr_system3_prereg_draft.md`. They will be decided after C1b reports, and nothing runs.

- adaptive curriculum sampling (w ∝ p̂(1−p̂), with a Beta prior);
- the Dr. GRPO normalization fix, and DAPO's clip-higher and dynamic sampling (arXiv 2503.20783, 2503.14476);
- NanoProof-style proof simplification and hypothesis renaming and shuffling, as a remedy for the replay over-fitting that the C1 diagnosis found.

## Addendum, 29 December 21:45 CET: dquell on ribeiro (owner decision)

Plum: the zahedi rule for dquell's nice-19 jobs also applies on ribeiro. This replaces the "do not reclaim" line above. To take the card, use the **voluntary handoff**:
1. Open an empty CUDA context on the card.
2. Wait at most 60 s for dquell's job to yield.
3. If it does not yield, release the context and run alongside it in the free memory.

Never send Unix signals, and never touch any process other than dquell's nice-19 jobs. Record each handoff attempt and its outcome in `reports/ribeiro/STATUS.md`.
