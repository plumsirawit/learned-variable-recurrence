# Owner decisions: R-LN focus, one dense control, C2 gate kept, January Euler budget

29 December 2026 · Director · **Owner decisions (Plum, in session).** For Science, Prover-Euler and FormalMath.

1. **One dense control.** From now on, expert iteration and RLVR train only R-LN models: R-LN-21M, plus R-LN-42M from C2 on. **D8-42M is the single dense control**, and it enters only confirmatory, preregistered comparisons. There are no further runs of D4-42M, G4-42M or D8-84M. The Programme C comparison stands as the preliminary architecture result. C1b runs as frozen.
2. **The C2 gate stays.** C2 runs only if C1b beats its control. If C1b fails, the next step is a further diagnosis of why expert iteration does not help, not RLVR. Science proposes that diagnosis on non-benchmark signals, in the same way as D0–D3.
3. **January Euler budget: 200 GPU-h** for Programme C follow-ups (C1b remainder, C2 if gated in, and diagnoses), within the standing caps of 16 GPUs, 256 cores and 1,024 GB. Plum's intent is that Euler may use its full capacity inside those caps. More than 200 GPU-h comes back to Plum with a projection.

Unchanged:
- miniF2F, PutnamBench and the development panel are never training targets;
- miniF2F Test is kept for confirmatory runs;
- the post-pin Mathlib slices are the everyday development signal.
