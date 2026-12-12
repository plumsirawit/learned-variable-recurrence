# Draft plan: phase v2-B (not frozen; written 2026-12-12 16:45 while v2-A runs)

v2-A so far: per-iteration (trace) supervision makes a looped block learn a reusable pointer-chasing
step that extrapolates from 1–4 to 5–8 hops (≈90–96% OOD vs ≈30% for every other arm), but
(a) it degrades beyond 2× the training length (far 9–16: ≈32%), (b) the counter-dependent T2 step
does not extrapolate, and (c) 16-row lookups (T4 n=16) are not learned by any arm at this budget.

The hand-built constructions (reports/capacity.md) solve all of these with <1.4k nonzero weights,
using counter-free, absorbing updates. So the gap is learnability, and specifically SGD's
preference for solutions that read an implicit iteration index.

## Questions for v2-B (in priority order)

1. **Far extrapolation (T1, 9–16 hops).** Is the drift from the hidden-state norm or position
   growing with iterations, or from an implicit counter? Diagnostics on saved weights (no training):
   per-iteration probe of decoded vertex accuracy vs t; hidden-state norm vs t; cosine similarity
   of z_t to z_{t-1} after the walk is absorbed.
   Candidate fixes, each one small run: (i) per-iteration LayerNorm / state re-normalisation,
   (ii) "state discretisation": decode → argmax → re-embed between iterations (a hard bottleneck
   that removes any continuous counter; straight-through training), (iii) random extra
   iterations during training past absorption (teaches the fixed point).
2. **Learned depth (Gate I-A).** Halting head trained with trace-derived targets (stop when the
   decoded state stops changing), so test-time depth is chosen per input, not given by an oracle.
   This is the original "input-dependent number of reuses" question.
3. **T4 at n=8** (the n=16 lookup is a learnability wall for every arm, so it is uninformative about
   looping). Possibly with a size curriculum n=8→16 on the trace arm.
4. **T2 with a discrete bottleneck** (same as 1-ii): does removing the continuous state let SGD find the
   counter-free consume step that the construction uses?
5. Gates II/III (sequential / hierarchical modules) only after 1–2. Prerequisite: H2a holds on ≥2 seeds.

## Efficiency angle (big picture)
The positive T1 result is a 2M-parameter model whose capability scales with test-time
iterations instead of parameters, but only when every iteration is supervised. Trace supervision
is cheap for synthetic tasks. For real math reasoning the analogue is step-level supervision
(process rewards / verified intermediate states). The discrete bottleneck in (1-ii) is the bridge
to "reasoning in a learned discrete state space", which would also make iterations inspectable.

## Owner decisions (2026-12-12 23:40)
- v2-B direction delegated to Claude. Order: (a) bounded/discrete loop state first (loopln probe, then discrete argmax→re-embed bottleneck); then (b) a learned halting head on the best variant.
- GPU use from Mon 14 Dec under the owner's reservation is approved (75% default, ≤90%; per-job VRAM cap; CUDA_VISIBLE_DEVICES guard for CPU jobs stays).
