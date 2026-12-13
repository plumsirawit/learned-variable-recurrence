# Diagnostics log (Phase 1, protocol v1 failure analysis)

All toy runs are CPU-only, single-task, on separate generated samples (not dev/test): U architecture,
AdamW lr 1e-3, batch 64. Scripts: `scripts/diag_toy_t1.py`, `scripts/diag_toy_lookup.py`.

| Toy (T1 inputs, h=1) | Target | Steps | Result |
|---|---|---|---|
| copy_start | start vertex (fixed position 66) | 800 | 100% by 600 steps |
| succ_of_0 | successor of vertex 0 (fixed position 2) | 800 | 100% by 400 steps |
| succ_of_start, sinusoidal | real T1 h=1 label | 8,000 | chance (loss ≈ ln 32) |
| succ_of_start, sinusoidal + √d embedding scale | real T1 h=1 label | 1,500 | chance |
| succ_of_start, RoPE | real T1 h=1 label | 4,000 | chance |

Interpretation (provisional): the plumbing is fine (fixed-position reads are learned fast). The
content-addressed lookup, i.e. "find the start vertex's row, read the next position" (an
induction-head-like circuit), sits on a long optimisation plateau: at initialisation, attention
averages over positions and the label carries almost no gradient signal. The P0 v1 budget
(6,000 updates for U) is far inside that plateau for every task. GPU pilots (10×B, LR 3e-4 vs 1e-3)
are queued; meanwhile a 20,000-step CPU RoPE toy is running.

The RoPE option is implemented as model config `pos: "rope"`. The default `"sin"` keeps v1 configs
bit-identical. It becomes a protocol change only if adopted uniformly in a v2 amendment.

## v2 probes, key learnability findings (2026-12-12 05:40)
- **Answer-only recurrence does not learn an iterative step.** Gate I trained at the oracle depth
  (k = number of letters) on T2 (n=8, lengths 1–4) reaches 100% IID but only 3% at lengths 5–8,
  the same as U (6%). Looping longer at test time does not extrapolate: the shared block does
  not become "apply one letter".
- **Lookup is learned eventually; composition is not.** U on T1 n=8 (RoPE, LR 1e-3, 15.5k
  steps): 1 hop 97%, 2 hops 24%, 3 hops 21%.
- LR 3e-4 (the spec's value) is far too low at this scale and budget. 1e-3 turns T2(n=4/8,
  lengths 1–4) from 0% into 100% IID.
- T1 small-n OOD scores (n=4: 55%) reflect short permutation cycles, not extrapolation.
- T4 OOD > IID at n=12/16 (shortcut, probably fewer remaining candidates on long paths): the T4
  distractor design must be re-audited at v2 sizes.
- Next: trace-supervised Gate I probe (batch 5), with per-iteration targets for T1/T2.

## Trace probe, partial (2026-12-12 06:20)
- Trace-supervised Gate I on T2 (n=8, lengths 1–4): 100% IID, **0%** at lengths 5–8. A
  per-step target alone does not give extrapolation. Suspected confound: word slots 5–16 are
  always PAD in IID training, so "read the next letter" was never trained at those positions.
  Test: random word offset within the window (`t2_offset`, run b6).
- Trace-supervised T1: n=8 47% IID (3.5k steps), n=16 and n=32 at chance. Each iteration is
  a one-hop content lookup, and that primitive itself learns slowly (U needed about 15k steps for
  1 hop at n=8). The T1 bottleneck is *learning lookup*, not composing it.

## Trace batch final + positional test (2026-12-12 06:55)
- T2 trace (n=8, train 1–4): OOD 1%. With random word offsets (all slots seen): OOD 2%.
  **Positional coverage is not the cause.**
- T2 trace with v1 lengths (train 1–8): length 9 67%, 10 13%, then 0. The loop extrapolates
  about 1 step. Hypothesis: the step counter / letter pointer is held in an unanchored latent
  form that drifts outside the trained range.
- Literature: looped transformers that length-generalize use **input injection** (re-adding
  the input embedding at every iteration) and per-step-local algorithms (Fan et al. 2024,
  "Looped Transformers for Length Generalization"). Our Gate I has no input injection.
  Batch 6 tests z_{t+1} = R(z_t + z0) - z0 (answer-only and trace), plus T1 lookup
  learnability fixes (n-curriculum {4,6,8}, batch 128).
- T1 trace n=8: 74% IID at 6k steps (U answer-only 13%), so traces do help T1, but
  n=16 and n=32 stay at chance: lookup over larger tables is not found in 6k steps.

## Input injection (batch 6, 2026-12-12 07:35)
- Input injection does not fix T2 extrapolation: answer-only 3%, trace 1%, trace+offset 1% at
  lengths 5–8 (all 100% IID). Trace v1len: 9→1% (worse than without injection, 61%).
- Working hypothesis: T2's per-iteration rule as posed needs a *counter* ("apply letter t").
  Learned counters do not extrapolate. T1's rule is counter-free (follow the pointer from the
  current vertex, held in the state).
- Test (batch 7): **full-state trace with a local rule**. Each iteration shifts the remaining
  word left by one slot (a relative-position op) and applies the front letter. The array and
  the remaining word are both supervised every iteration. Prediction: if the learned step is
  local and translation-invariant, it extrapolates.
- T1 lookup: n-curriculum {4,6,8} did not help (U 20%, Gate I trace 25% at n=8). Batch 128
  helps (U 49% at 2.5k steps vs 13% at bs 32). Lookup learning is data-hungry; batch 7 runs
  12k steps at bs 128.

## Full-state trace (batch 7, 2026-12-12 08:15)
- Shift-left full-state trace: 100% IID, 4% at lengths 5–8; with injection 0%; v1len 9→3%.
- Confound found: without offsets, word slots beyond 4 never hold letters in training, and
  the shift rule moves unseen content into them. Batch 8 adds **random offsets** plus an
  **in-place consume** rule (each pass erases the leftmost remaining letter; "leftmost" is
  decidable locally from the left neighbour). It also runs shift+offset.
- Two clearly-failed batch-7 T2 runs were stopped early to stay within the CPU cap.

## FIRST POSITIVE: trace-supervised loop extrapolates on T1 (2026-12-12 08:56)
- Gate I, per-iteration trace (vertex after t hops), T1 n=8, batch 128, LR 1e-3, RoPE,
  trained on hops 1–4 only, 2.5k steps: **IID 99.8%, OOD 83.8%** (5: 95%, 6: 93%, 7: 80%,
  8: 64%). U (answer-only, same batch): IID 51%, OOD 31%.
- The T1 step is counter-free: the state carries the current vertex, and the step is one
  lookup. The decay with hops is consistent with a small per-step error compounding.
- T2 with the local consume rule plus offsets: still 0.1% at lengths 5–8. Batch 9 separates
  "more letters than seen" from "more iterations than run" (train on lengths 1–8 with at most
  4 supervised iterations) and adds the answer-only Gate I control on T1 at batch 128.

## v2-B diagnostic 1: why the T1 loop stops extrapolating (2026-12-12 17:55)

`scripts/diag_drift.py v2A_I_trace_t1_s17 20 dev_far`: roll out R for 20 iterations on 1,000 dev_far examples and decode every iteration. T1 has no terminal, so the true t-hop vertex is defined for every t. Output: reports/diag/drift_v2A_I_trace_t1_s17.json.

| t | 1 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 12 | 16 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rollout acc | 1.00 | 1.00 | .997 | .989 | .93 | .79 | .53 | .35 | .35 | .30 | .26 |
| local step acc | 1.00 | 1.00 | .997 | .986 | .92 | .75 | .49 | .28 | .17 | .18 | .17 |
| ‖z_t‖ (slot 0) | 81 | 113 | 123 | 133 | 142 | 152 | 164 | 177 | 210 | 295 | 399 |
| cos(z_t, z_{t-1}) | – | .967 | .977 | .983 | .986 | .989 | .991 | .993 | .995 | .998 | .999 |

**Reading:** the learned step is exact while ‖z‖ stays in the trained range (t ≤ 4: 81–113). It fails as the residual-stream norm grows past it. Local step accuracy (applying succ to the model's own previous belief) collapses, so this is the step breaking, not an early error propagating. The norm grows monotonically with t (residual updates accumulate), so the norm is an implicit iteration counter. This is the same failure mode suspected for T2. It also suggests the counter-free hand-built constructions work because their updates overwrite state instead of accumulating.

**Fix under test:** `renorm` (train_v2 option, off in v2-A): after each R application, rescale every token back to its encoder-output RMS. It is parameter-free. Run `v2B_I_trace_renorm_t1_s17` (lvr-jobs:v2Brn, 4 threads); compare against v2A_I_trace_t1_s17 on dev_far.

### Seed 18 comparison (19:50)

`diag_drift.py v2A_I_trace_t1_s18 20 dev_far` (far EM 58.7%, vs 31.8% for s17):

| t | 1 | 4 | 6 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 16 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rollout | 1.00 | 1.00 | .999 | .981 | .96 | .89 | .76 | .63 | .47 | .34 | .28 | .24 |
| local | 1.00 | 1.00 | .999 | .981 | .95 | .87 | .76 | .62 | .47 | .36 | .26 | .21 |
| ‖z_t‖ | 106 | 142 | 168 | 194 | 207 | 218 | 229 | 239 | 249 | 258 | 275 | 307 |
| cos | – | .67 | .77 | .85 | .88 | .91 | .93 | .96 | .97 | .99 | .995 | .999 |

The same signature: the norm grows about 12 per iteration, and the step fails gradually once ‖z‖ leaves the trained range (≤142). Seed 18 tolerates more overshoot (exact to about 1.4×, half-accuracy at about 1.75× the trained norm). For s17 those figures are about 1.25× and 1.45×. Its state also changes more per step (lower cos), i.e. less of the state is a static accumulated residual. Accuracy collapses as cos → 1, when the update becomes negligible relative to the accumulated state. Both seeds support the norm/accumulation account.

## v2-B fix probes, first results (2026-12-12 23:59)

- `renorm` (hard per-token RMS reset each iteration), T1 s17 final: IID 52.7 / OOD 23.2 / far 17.1, against the baseline's 100 / 89.9 / 31.8. It **hurts learning badly**: only 1-hop is learned (96.6%).
- `loopln` (learnable LayerNorm on each loop output): 16 / 13 at 2k steps, against a baseline of 50 / 28 at 2k. Also impaired so far; still running.
- Reading: in this setup, SGD seems to *use* the growing residual (norm as a counter or scaffold) to learn the step. Bounding the norm removes that scaffold instead of yielding a counter-free step.
- New probe, `disc` (discrete interface state): each iteration restarts from the encoder output, z_t = R(z0 + E[v_{t-1}]) with v = the decoded query-slot values (argmax at test; teacher-forced with traces in training). Nothing accumulates across iterations, so no continuous counter can exist. This mirrors the hand-built construction. Run `v2B_I_disc_t1_s17` (lvr-jobs:v2Bdc, 6 threads). For T2 the decoded array alone is not a sufficient state (the next letter position is needed), so T2 needs a consumed-marker state. Deferred.

## v2-B RESULT: a discrete interface state gives exact length generalisation (2026-12-13 02:05)

`v2B_I_disc_t1_s17` (Gate I, z_t = R(z0 + E[v_{t-1}]), trained on 1–4 hops with teacher-forced traces), evaluated mid-run at ckpt step 3000 with `scripts/eval_disc.py` (argmax rollout, oracle depth k = hops):

| split | 1–4 (IID, subset) | 5–8 (OOD, subset) | 9–16 (dev_far, full) | 20 hops (fresh) | 24 | 31 |
|---|---|---|---|---|---|---|
| EM | 100 | 100 | 99.4 | 99.6 | 100 | 99.8 |

Compare the trace-supervised baseline Gate I (continuous state): far 31.8 / 58.7 / 65.6 across seeds, degrading with depth. With a discrete state nothing accumulates across iterations, so no implicit counter can form. SGD then finds the exact, reusable step, which matches what the hand-built H-cap construction does. It also learns faster than the baseline (83/52 at 1.5k steps vs 41/29).

Caveats: (1) per-iteration supervision (traces) defines what the interface symbol means; answer-only training of a discrete loop needs straight-through or RL and is untested. (2) Depth is still given by an oracle; learned halting is next. (3) One seed so far; s18 and s19 launched at 02:00. (4) The hop count appears in the input as a token (values ≥ 5 never seen in training); the model evidently ignores it.

`loopln` stopped at 4k steps (21/15, still near chance): bounding the continuous state impairs learning.

### Update 04:05: disc s17 final; disc on T4 with fixed-point halting

- `v2B_I_disc_t1_s17` final (6k steps, weights.pt): dev IID 100 / OOD 99.6 / far 99.2 (each d from 9 to 16 between 98.8 and 99.6); fresh chains of 20 / 24 / 31 hops: 98.0 / 99.2 / 99.0. Slightly below the 3k checkpoint (99.6/100/99.8), within noise.
- `v2B_I_disc_t4_s17` (T4: n = 16, 3 absorbing terminals; disc state; trained on d = 1–4 with k = d + U{0..3} iterations and absorbing traces). Evaluated mid-run at ckpt step 1000:

| d | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| EM, oracle depth k = d | 98.0 | 97.2 | 96.6 | 97.4 | 97.4 | 96.6 | 98.2 | 96.6 |
| EM, **halt at fixed point** (no depth given, kmax 40) | 98.2 | 97.2 | 97.2 | 98.0 | 97.8 | 96.8 | 98.2 | 96.8 |
| mean R applications before halting (−1) | 1.11 | 2.15 | 3.19 | 4.16 | 5.05 | 6.17 | 7.09 | 8.08 |

For comparison, every v2-A arm on T4 (U/I × answer/trace, 3 seeds, and U_long) sits at the 25% floor (IID 24–34, OOD 20–26). So the discrete state turns T4 from unlearnable into nearly solved at 1k steps. With absorbing over-run training, "the state stops changing" becomes a learned, counter-free halting rule: the number of iterations tracks the true depth (≈ d + 0.1) and the model generalises to 2× depth with no oracle. Interpretation: with z_t = R(z0 + E[v]), each iteration is a single "look up succ(v)" query, which is the step the continuous models never learned to isolate. Seeds 18 and 19 were launched at 04:04 (lvr-jobs:v2Bt4r).

### Update 06:40: disc s19 is held back by the unseen hop-count token, not by a bad step

- `v2B_I_disc_t1_s19` final: IID 100 / OOD 79.8 / far 67.8; fresh 20/24/31 hops 64.2/64.8/67.8. Accuracy is **flat in depth**, which is not the decay pattern a per-step error rate would give.
- `scripts/diag_hoptoken.py`: replacing the input's hop-count token num(h) with any value seen in training (1–4) gives **100.0% on dev_ood and dev_far** (oracle depth k = h). So s19's step is exact. Its errors come from num(h) for h ≥ 5. Those values never occur in T1 training (n = 8, h ≤ 4, so NUM tokens ≥ 8 are never seen), their embeddings are untrained, and they perturb z0. Seeds 17 and 18 happen to be insensitive to them.
- Implication: all 3 disc seeds learned an exact successor step. The residual s19 failure is an input-OOD artifact of the benchmark encoding. The same artifact may contribute to the v2-A I-trace far-OOD failures (checking: `diag_hoptoken.py v2A_I_trace_t1_s{17,19}`).
- New runs `v2B_I_discmh_t1_s{19,20}` (option `mask_hops`: num(h) replaced by PAD in training and evaluation; depth comes only from k), lvr-jobs:v2Bmh.
- Hop-token check, all done:

  | run | dev_ood, true h | dev_ood, h set to 1–4 | dev_far, true h | dev_far, h set to 1–4 |
  |---|---|---|---|---|
  | disc s17 | 99.6 | 100 | 99.2 | 100 |
  | disc s19 | 79.8 | 100 | 67.8 | 100 |
  | v2-A I-trace s17 | 90.0 | 92.0–94.7 | 31.8 | 29.6–33.1 |
  | v2-A I-trace s19 | 99.9 | 99.8 | 65.6 | 64.1–65.4 |

  For the continuous-state loop the hop token is **not** the cause: far OOD is unchanged with in-range tokens, which confirms the drift (norm-as-counter) diagnosis. For the discrete-state loop, once the token is neutralised, **all three seeds are exact (100%) on 9–16 hops.**

### Update 07:45: T4 final; answer-only straight-through fails; new probes

- `v2B_I_disc_t4_s17` final (6k): **100.0% at every d = 1–8**, both with oracle depth and with fixed-point halting. Halting step = d exactly for every example (mean 1.00, 2.00, …, 8.00). s18 and s19 are at 100/100 (subset, 4.5–5k steps).
- `v2B_I_discst_t1_s{17,18}` (answer-only, straight-through state) final: IID 53.7 / 52.9, OOD 26.4 / 28.5, far 27.3 / 29.5. By depth: d = 1 is 99–100%, d = 2 is 42–47%, d ≥ 3 is near chance. The step from the NULL state (one hop from the input's start vertex) is learned, but it is never transferred to the "apply the step to state v" input. Biased ST gradients do not discover the compositional use of the state. Same level as continuous I-ans (58–85 / 30–45).
- Launched (exploratory):
  - `v2B_I_discrl_t1_s{17,18}`: answer-only with REINFORCE on sampled intermediate states. Reward = final log-likelihood with a batch-mean baseline; mask_hops.
  - `v2B_I_discmark_t2_s{17,18}`: T2 with a two-part discrete state, the array (n query slots) plus a "consumed" mark on each word letter, predicted by a small head on the word positions and fed back through a mark embedding. This is a counter-free pointer: each step should find the first unmarked letter, apply it, and mark it. Trace-supervised.

### Update 09:30: replication complete for T1 and T4; T2 marks

- **T4 disc, 3/3 seeds final** (s17, s18, s19; 6k steps): 100.0% at every d = 1–8 with oracle depth **and** with fixed-point halting; halting step = d for every example. Fresh deeper graphs (1 distractor terminal, since the 3-terminal generator caps depth at 8 for n = 16), with self-halting and no depth given: **100% at depth 8, 10 and 12 for all 3 seeds**, mean halting step exactly 8.0 / 10.0 / 12.0. That is 3× the trained depth.
- **T1 disc with the hop token hidden** (`mask_hops`; s19, s20) final: IID / OOD / far = 100 / 100 / 100 for both seeds, and fresh 20 / 24 / 31 hops = 100 / 100 / 100. Seed 19, which was hurt by the unseen hop token, is now exact.
- **T2 disc + consumed marks** (s17, s18) at 4k: IID 100, OOD 22–23%. This is above the continuous I-trace (11–17) but far from solved. Hypothesis: word positions 4–7 never hold letters in training (word length ≤ 4), so the mark/pointer mechanism never sees those slots. Launched `discmarkws` (s17, s18): the same model with a random word offset inside the 16-slot window during training. At 1k steps it is at 97/32 and 100/48, already above the no-shift runs at the same step.
- **Answer-only REINFORCE** (s17, s18) at 4k: 42/35, 42/30. Not learning composition so far (same level as ST and continuous I-ans).

### Update 10:15: answer-only RL fails; T2 failure located (novel local states, not depth)

- `v2B_I_discrl_t1_s{17,18}` (answer-only REINFORCE) final: IID 51.6 / 50.6, OOD 31 / 32. By depth: d1 98–100, d2 60–63, d ≥ 3 at chance. This is the same pattern as straight-through: the 1-hop step from the NULL state is learned, but its use on the model's own state is not. **Neither ST nor REINFORCE discovers the meaning of the interface symbol from answers alone** at this budget. Per-step supervision, or some other grounding, is needed (see the idea below).
- `scripts/diag_t2mark.py` (per-step array and mark accuracy; oracle-mark rollout), on dev_ood:
  - `discmark` s17 (no shift): steps 1–4 are exact; **step 5 fails** (marks 0%, array 57%) even with oracle marks. The letter at word position 4 sits in a slot that never held a letter in training.
  - `discmarkws` (random word offset) at 4.5k: the position failure is gone (d = 5 is 100%), but words with **more than 4 letters** are new inputs. In s17 the mark head breaks (marks about 0–25% from step 1 when d ≥ 6; with oracle marks EM is 96 / 80 / 63 for d = 6/7/8). In s18 the marks are right but the array update degrades as more letters are present (oracle-mark EM 82 / 47 / 28).
  - Reading (working hypothesis, later called the coverage principle; empirical, not a theorem): the discrete step extrapolates in depth **when every local state met at test time is inside the training distribution of local states**. For T1 and T4 the local state (graph, current vertex) is always in-distribution. For T2 the local state (array, word, marks) contains a longer word at test time.
- New runs `v2B_I_discpm_t2_s{17,18}` (+ `discpmnows_s17`, which omits the shift): training starts mid-word. Up to 4 letters are pre-marked as consumed, and the initial state is the array after them (`premark` 4). The iteration count stays ≤ 4 and the word length stays ≤ 8, but training now covers every local state the test rollouts reach.
- Idea for answer-only grounding (not yet run): put the state in the input's own alphabet, i.e. rewrite the START token. The 1-step map learned from d = 1 examples is then exactly the step applied to the state, so answer-only training on short chains would ground it. This turns the loop into a bounded-context input-rewriting system, which is related to scratchpads but without a growing context.

### Update 11:05: T2 premark works in 2 of 3 runs; postfix added

- `discmarkws` finals: OOD 27.0 (s17) / 65.6 (s18).
- `discpm` (premark 4) at 3k steps (dev subset): s18 (shift) **100 / 100**; `discpmnows` s17 **100 / 98.2**; s17 (shift) 99.4 / 31.8.
- diag_t2mark on the failing s17 (shift): words of ≥ 6 letters fail from **step 1**, with marks wrong from the start. In premark training the unconsumed count is always ≤ 4 (a long word always has a marked prefix), so "≥ 5 unconsumed letters" is still a new local state. Seed 18 happens to generalise over it; seed 17 does not.
- Added `postfix`: q0 ∈ U{0..4} trailing unconsumed letters beyond the k processed ones, with the target set to the state after k steps (from the trace), not the final answer. With premark + postfix, training covers every (consumed prefix, unconsumed suffix) combination met at test, while iterations stay ≤ 4. Runs: `v2B_I_discpf_t2_s{17,18,19}` (lvr-jobs:v2Bpf).

### Update 12:10: T2 premark finals; postfix fixes the remaining seed; coverage limit confirmed

- `discpm` finals (dev, full): s18 **100 / 100** (each d = 5–8 at 100%); `discpmnows` s17 100 / 91.7 (d8 70.6); s17 with shift 100 / 31.5 (only d5 learned; ≥ 6 unconsumed letters never seen).
- `discpf` (premark + postfix) at 2.5k: s17 99.8 / **91.8** (was 31.8 without postfix), s18 100 / 100, s19 99.8 / 99.8.
- Beyond the splits (fresh words, `diag_t2mark.py`): `discpm` s18 scores L = 10: **100%**, L = 12: 1.4%, L = 16: 1.2%; `discpmnows` s17 scores 13 / 0.2 / 0. Training covered words of ≤ 8 letters, so the step extends a little past that (10) and then breaks.
- **This confirms the coverage principle.** For T2, depth extrapolation is bounded by the input lengths covered by the local-state distribution in training, not by the number of training iterations. The loop with ≤ 4 iterations is exact up to the covered word length. In T1 and T4 the local state does not grow with depth, so depth extrapolation is unbounded there (31 hops; self-halting at 3× depth). The postfix runs (words up to 12, word positions up to 16) should push the T2 limit out; checking at their finals.
- New (12:05): `annot` option for T3 (mod-7 expression trees in prefix form). The discrete state is a value annotation on every operator token. At iteration i, operators whose subtree height ≤ i + 1 carry their value; the others carry NULL. The annotation is predicted by a head on the body positions and fed back through an embedding. One tree level per iteration (k = depth), teacher-forced with these per-token targets. This is the general form of the "discrete per-token scratch state" idea: T1/T4 use one query slot, T2 uses array + marks, T3 uses values on operator nodes. Runs `v2B_I_discan_t3_s{17,18,19}` (trained depth 1–2, OOD depth 3).

### Update 13:25: T2 postfix finals (3/3 at 100% OOD); T3 per-operator annotation fails OOD; T3 rewrite state launched

- `discpf` (premark 4 + postfix 4 + word shift) finals, full dev: **s17, s18, s19 all 100 / 100** (each d = 5–8 at 100%). Fresh words (`diag_t2mark.py`): L = 10 / 12 / 16 = 98.8 / 81.4 / 3.8 (s17), **100 / 100 / 100** (s18), 98.2 / 91.2 / 1.8 (s19). Training now covers words up to 12 letters, and accuracy holds roughly up to that, then breaks (except s18, which also generalises to 16). Same coverage reading as at 12:10, with the bound pushed out.
- `discan` (T3: per-operator value annotation as the state) finals: IID 100 / 99.75 / 100, **OOD (depth 3) 19.6 / 21.1 / 18.0** (chance ≈ 14%). Fails in every seed. Reading (not yet probed per step): at depth 3 an operator's second child starts after a first child of up to 7 tokens, while in depth ≤ 2 training it is at most 3 tokens. Finding the operands of an annotated operator is therefore a span-length problem that grows with depth, so the local state is again not covered (as in T2).
- New option `rewrite` (+ `holes`): **the state is the expression itself**. Each iteration re-encodes the current expression and predicts its one-step reduction token by token: every operator with two number children becomes the number of its value, and its children become PAD (masked out of attention). k = depth; the final iteration reads the answer from the query slot. In training it is teacher-forced with true reductions; at eval the model's own argmax rewrite is used. The `holes` augmentation inserts random PAD runs (up to 6) in training expressions, so the "holey" expressions that arise when depth-3 trees are reduced are covered by depth ≤ 2 training data. A startup self-check verifies that d reductions leave exactly the label. This turns the loop into a learned term-rewriting system in the input alphabet, with bounded context and no growing scratchpad. Runs: `v2B_I_discrw_t3_s{17,18,19}` (holes 6) and the control `v2B_I_discrwnh_t3_s17` (no holes). Prediction: holes ≫ no-holes on depth 3. At 1k steps all are at IID 61–81 / OOD ≈ 20 (early).

### Update 14:05: T3 rewrite fails at depth 3, located: a non-root height-2 operator is a new local state; forest augmentation

- `discrw` at 4.5k steps: IID ≈ 100, OOD ≈ 19–22 in all seeds, and in the no-holes control too.
- `scripts/diag_t3rw.py` (s17 @4.5k, dev_ood depth 3, 512 examples):
  - Step-1 rewrite of the raw depth-3 expression: **0.0% exact**.
  - Step-2 rewrite from the oracle state: **100%**.
  - Answer from the oracle depth-1 state: **100%**.
  - Holes (PAD gaps) are therefore handled perfectly. The whole failure is step 1.
- Error pattern: the model collapses *every* non-root operator to a number, including the height-2 operators inside depth-3 trees. In depth ≤ 2 training, an operator with an operator child can only be the root, which is always the first body token, so "keep only the first operator" fits the training data perfectly.
  - This is the same coverage failure as T2: the configuration "operator with an operator child, not at the first position" never occurs in depth ≤ 2 single trees.
- Fix `forest` (0.5): half of the training rows become a concatenation of 1–3 trees of depth ≤ d (one with depth d; eval trees excluded by hash), so height-2 operators appear at non-first positions.
  - Supervision: the rewrite targets are the same local rule; the answer loss is masked on forest rows.
  - Depth trained stays ≤ 2, and each tree is still an in-distribution object.
  - Runs: `v2B_I_discrwf_t3_s{17,18,19}` (lvr-jobs:v2Brwf).

### Update 14:40: rewrite finals; forest raises T3 depth 3 to 50–58% at 2.5k; the residual error is localised; stray-operator augmentation

- `discrw` finals (holes, no forest): IID 100 / 99.95 / 100, OOD 19.2 / 19.1 / 20.1. No-holes control: 100 / 19.0. As diagnosed at 14:05, both fail OOD.
- `discrwf` (forest 0.5) at 2.5k (dev subset): OOD **58.0 / 49.6 / 57.0** (was ≈ 20). diag_t3rw on s17: step 1 is 52% exact, step 2 from the oracle state 97%, and the answer from the oracle state 100%.
- Token-level step-1 error on depth 3 (s17 @2.5k, 1024 trees), by (subtree height, preceding token):

  | Height / context | After a number | After an operator |
  |---|---|---|
  | 0 | 4.3% | 6.1% |
  | 1 | 3.5% | 6.4% |
  | 2 | 0.4% | **29.3%** |

  The root (height 3) has 0.1% error.
- **Every remaining error class is a configuration the training never contains.** Forests put height-2 operators after a number (fixed: 0.4%), but never directly after an operator (the first child of the root in a depth-3 tree).
- Fix `stray` 0.5: in forest rows, a random operator token is placed before each tree with probability 0.5. The target is still the same local rule (`reduce_once` on the string), so every "operator, then a subtree" context occurs at depth ≤ 2. Runs: `v2B_I_discrwfs_t3_s{17,18,19}` (lvr-jobs:v2Brwfs).
- Methodological note: this is a constructive loop. Diagnose the uncovered local state, then cover it with in-distribution (depth ≤ 2) material. For a rewrite system the training distribution is over *contexts of the step*, not over whole problems, so data-coverage design is the main lever.

### Update 15:25: **T3 depth extrapolation, forest finals: depth-3 EM 97.4 / 95.1 / 85.3** (v2-A: every arm ≈ 20–25%)

- `discrwf` (rewrite + holes + forest 0.5), full dev: IID 100 / 100 / 100, **OOD (depth 3, never trained) 97.35 / 95.1 / 85.25**.
- diag_t3rw, dev_ood:
  - Step-1 rewrite exact: 96.3 / 92.6 / 80.9.
  - Step 2: ≥ 99%.
  - Answer from the model's own state: 97.1 / 94.5 / 84.0. All residual error is in step 1, i.e. the uncovered "operator, then height-2 subtree" context.
- Fresh deeper trees (rollout, k = depth, 512 each), seeds s17 / s18 / s19:

  | Depth | s17 | s18 | s19 |
  |---|---|---|---|
  | 4 | 80.9 | 85.0 | 71.1 |
  | 5 | 47.1 | 47.1 | 39.3 |

  Chance ≈ 14%. A step error rate of e per hard context compounds with the number of such contexts, which grows with depth.
- `discrwfs` (+ stray) at 3.5k (subset): OOD 68.8 / 90.6 / 71.7, still rising. Finals ≈ 16:20 decide whether covering the last context gives near-exact depth 3 and better 4–5.

### Update 16:25: stray finals (no gain); residual errors are far-context effects; local-step architecture + string-domain training

- `discrwfs` (forest + stray) finals, s17 / s18 / s19:

  | Split | s17 | s18 | s19 |
  |---|---|---|---|
  | IID | 100 | 100 | 100 |
  | Depth 3 | 84.1 | 91.2 | 79.5 |
  | Fresh depth 4 | 63.5 | 79.3 | 62.9 |
  | Fresh depth 5 | 32.8 | 36.7 | 29.1 |

  Not better than forest alone (97.4 / 95.1 / 85.3).
- `scripts/diag_t3ctx.py` (step-1 token error by subtree height, preceding token and parent = root):
  - `discrwf` s17 is ≈ 0 in every class (≤ 0.9%).
  - `discrwf` s19 and `discrwfs` s17 fail mainly on **a number that is a direct child of the root and follows a number** (60% / 68% token error): the trailing operand in "op [height-2 subtree] num".
  - Which context fails varies by seed. The step uses far context (global attention), and depth ≤ 2 material cannot cover all far contexts.
- Coverage count, windows of ±w live tokens over the op/number pattern, all intermediate states, depth ≤ 2 training (20k rows) vs 500 test trees:

  | Setting | Uncovered windows, depth 3 | Depth 4 | Trees with any uncovered window, depth 3 |
  |---|---|---|---|
  | w = 2, forest | 8/35 | 19/46 | 485/500 |
  | w = 2, forest + stray | 2/35 | 9/46 | 121/500 |
  | w = 3, forest + stray | 11/72 | 56/136 | 220/500 |

  Runs of ≥ 4 operators exist only at depth ≥ 4, so **no depth ≤ 2 tree distribution covers the local contexts of deep trees**. Pure tree-level coverage has a ceiling for T3.
- Two changes:
  1. **`local` 1.** Body tokens attend only within ±1 position per layer (3 layers before the rewrite head, so ±3 receptive field; query slots read globally), and the expression is **compacted** after each rewrite (PAD removed, a fixed tape operation, not learned). The step then depends only on a bounded window.
  2. **`randstr` 0.3.** 30% of rows are random op/number strings (length 3–20) with one supervised rewrite; the answer is masked. The rewrite rule is a string rewrite, and this trains it on its full domain. **This changes the claim**: random strings contain deep fragments for single-step rewriting. The OOD test then measures whether a locally learned step *composes* over more iterations (≤ 2 trained, 3–5 tested) on whole expressions, not whether it extrapolates to new local contexts.
- Runs (lvr-jobs:v2Brwl):
  - `v2B_I_discrwl_t3_s17`: local, forest + stray, pure depth ≤ 2 data.
  - `v2B_I_discrwlr_t3_s{17,18,19}`: local + randstr.
  - `v2B_I_discrwr_t3_s17`: global attention + randstr, a control for locality.

### Update 17:45: **locality + full-domain step training ⇒ exact T3 to depth 10 (3/3 seeds)**; locality is necessary

Finals (full dev), with `diag_t3rw.py` on fresh trees (512 per depth; model's own rollout, k = depth):

| Run | Attention | Step training data | IID | Depth 3 | Depth 4 | 5 | 6 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| `discrwlr` s17 | local ±1/layer + compaction | trees ≤ 2 + random strings | 100 | **100** | 100 | 100 | 100 | 100 | 100 |
| `discrwlr` s18 | local | same | 100 | **100** | 100 | 100 | 100 | 100 | 100 |
| `discrwlr` s19 | local | same | 100 | **100** | 100 | 100 | 100 | 100 | 100 |
| `discrwr` s17 | global (holes) | same | 100 | 99.95 | 100 | 64.5 | 44.5 | 20.9 | 19.7 |
| `discrwl` s17 | local | trees ≤ 2 only (forest + stray) | 100 | 96.7 | 89.5 | 82.4 | 65.2 | 46.3 | 37.9 |
| `discrwf` s17 (15:25) | global (holes) | trees ≤ 2 only (forest) | 100 | 97.4 | 80.9 | 47.1 | – | – | – |

- Fresh depth ≥ 6 trees are filtered to bodies ≤ 70 tokens, which biases them toward skewed shapes. Depth-3 dev is unfiltered.
- **Reading:**
  1. A step that sees only a bounded window **and** is trained on all windows composes exactly over ≥ 5× the trained iteration count, with no deep whole-problem examples ever trained. With 3/3 seeds at 100% through depth 10, the loop computes the exact algorithm here.
  2. Full-domain training alone is not enough: the global-attention step trained on the same data decays from depth 5 (64 → 20%). The global step picks up far-context features that differ in long expressions, which is the same failure as the continuous-state drift in v2-A but in context space. **Locality is what turns local correctness into global correctness.**
  3. With pure depth ≤ 2 data, locality still helps a lot (depth 6: 65 vs < 47, depth 10: 38), but uncovered windows (runs of ≥ 4 operators) cap it, as counted at 16:25.
- **Claim scope (`discrwlr`):** the step sees random op/number strings, which contain deep fragments for single-step rewriting. The result says *a locally learned rewrite composes to arbitrary depth*. It does not say *depth ≤ 2 trees alone suffice*; that weaker setting is `discrwl`.
- Architectural takeaway for the big picture (efficient math reasoners): **a ~2M-parameter local rewrite step + a fixed compaction tape + iteration to a fixed point** is an exact, length-general evaluator for this expression language. Its training cost is the step's local context set, not the problem distribution. That is a concrete alternative to deep stacks and to unconstrained looped transformers.

### Update 18:55: T3 controls replicated (3 seeds each) + halting with no depth given

Fresh trees (512 per depth). Each cell is **rollout EM with k = depth / halting EM (iterate until the body is one token, no depth given) / fraction halting at exactly d steps**.

| Run (seed) | Depth 3 (dev) | d4 | d6 | d10 |
|---|---|---|---|---|
| `discrwlr` local + randstr (s17, s18, s19) | 100, 100, 100 | 100 / 100 / 100 (all) | 100 / 100 / 100 (all) | 100 / 100 / 100 (all) |
| `discrwr` global + randstr s17 | 99.95 | 100 / 51.8 / 51.8 | 44.5 / 12.7 / 13.3 | 19.7 / 0.4 / 0.4 |
| `discrwr` s18 | 100 | 99.8 / 60.0 / 60.2 | 41.6 / 17.4 / 18.4 | 14.3 / 0.8 / 1.2 |
| `discrwr` s19 | 99.95 | 100 / 51.2 / 51.2 | 37.1 / 11.7 / 11.7 | 16.2 / 0.4 / 0.4 |
| `discrwl` local, depth ≤ 2 trees only, s17 | 96.7 | 89.5 / 89.5 / 100 | 65.2 / 65.2 / 100 | 37.9 / 37.9 / 100 |
| `discrwl` s18 | 97.4 | 89.7 / 89.7 / 100 | 69.0 / 69.0 / 99.8 | 38.3 / 38.3 / 100 |
| `discrwl` s19 | 86.6 | 66.2 / 64.3 / 93.8 | 26.8 / 24.6 / 65.0 | 21.7 / 15.8 / 43.0 |

- **Local + full-domain step: exact with self-halting at every depth, 3/3 seeds.** It halts after exactly d rewrites in 100% of cases.
- **Global control (3/3 seeds):** at depth 4 the answer head is right (≈ 100%), but the *rewrite state* is corrupted in about half of the trees (halting 51–60%). The global model computes part of the answer through a non-iterative shortcut, and its state is not a faithful trace. This is the second reason to prefer a local step: its state stays interpretable and checkable.
- **Local, depth ≤ 2 trees only:** 2/3 seeds give 97 / 90 / 67 / 38 at depths 3 / 4 / 6 / 10, with exact halting, so errors are wrong values, not wrong structure. s19 is weaker (87 / 66 / 27 / 22). This is consistent with the coverage ceiling counted at 16:25.
