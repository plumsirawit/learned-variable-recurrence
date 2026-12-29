# Programme M200: a 200M looped prover with lemma recursion (preregistration DRAFT)

**Status: DRAFT for Plum's review.** Requested by director note `1301c4b6`, prereg 1. The name is provisional.
- **Nothing runs** until a director note approves it with costs.
- **Gated** by §8: no 200M compute before C1, Programme S stage 1, the BFS-Prover calibration pilot and the v0.5 data decision have reported.
- **Open values:** items marked **[fix at freeze]** are set from those reports and from measured rates, never from miniF2F outcomes of the M200 arms.

## 1. Question and endpoints

**Question.** A small looped prover is trained to propose lemmas and recurse into them, then improved by expert iteration and RLVR. Does it match or beat 7–8B open provers **at matched inference FLOPs** on miniF2F?

**Primary endpoint.** miniF2F Valid and Test verified solves, at matched inference FLOPs, against two baselines measured **in our harness**:
- BFS-Prover-V2-7B, a step-level prover (pilot protocol of director note `de5fdff7`);
- Goedel-Prover-V2-8B, a whole-proof prover sampled pass@k with the same cold verifier.

Valid and Test are reported separately and never pooled.

**Matched FLOPs: definition.**
- **Per call:** inference FLOPs ≈ 2 · N_eff · (prompt tokens + generated tokens), where N_eff counts non-embedding parameter applications per token. For a looped model that is (prelude + r · core + coda).
- **Prompt caching:** prompt FLOPs are counted once per prompt when caching is used, and per call otherwise, as actually run.
- **Per system:** FLOPs per problem are summed over all policy calls, from logged token counts, and checked against the profiler on a sample.
- **Comparison points:**
  1. the BFS-Prover pilot budget (8 expansions, k = 8);
  2. Goedel-Prover-V2-8B at pass@8.

  Our solver gets the same FLOPs per problem through more expansions. One large-budget search per problem gives the whole curve by the exact prefix property.
- **Also reported:** solves-against-FLOPs curves for every system.

**Secondary endpoints:**
- absolute pass@k at the baselines' published budgets, run in our harness, labelled as such;
- PutnamBench as a **stretch** only, on the fixed 50-problem seeded sample if the Lean 4.33.1 environment exists. PutnamBench is otherwise dropped (director `4b19657`).

**Interpretation limits (stated now).**
- Public provers may have seen benchmark-like data, so the baseline comparison is calibration-grade. It is not a clean contrast.
- Our models are trained only on protected-set-screened data.

## 2. Arms

| arm | architecture | unique params | role |
| --- | --- | ---: | --- |
| **L200** | looped: prelude 2 + core 4 (shared) × r + coda 2 blocks; d = 1280, 20 heads, FFN 5120, RoPE, pre-LN, carried-state LN after every core pass, input re-injection (as in the depth-curriculum draft §3b) | ≈ 180M (≈ 158M non-embedding + ≈ 21M tied embeddings at a 16k vocabulary); widen the FFN to 5,888 if the 200M target is to be exact **[fix at freeze]** | primary |
| **D200** | dense, 8 layers at the same d, heads and FFN | ≈ 180M | matched unique parameters |
| **D-F** | dense, 20 layers at d = 1280 (≈ 394M non-embedding), equal to L200's per-token compute at r = 4 | ≈ 410M | matched training FLOPs, run only if affordable (§7) |

**Trained at the target depth.** C0 showed that untrained test-time extrapolation fails.
- **Training depth:** r ~ 1 + Poisson(3), capped at 8, mean ≈ 4. **[fix at freeze]**: if the 42M depth curriculum reports first and H-D1 or H-D2 is supported, r̄ is the best stage's depth, capped by budget.
- **Long depths:** truncated BPTT through the last 8 iterations for r > 8.
- **Evaluation depth:** r = r̄. A test-time r sweep is descriptive only.
- **Seeds:** L200 gets training seeds 1 and 2; D200 and D-F get seed 1. A second D200 seed runs only if L200's seed gap exceeds 3 points on Valid.

## 3. Components

### 3.1 Hybrid Lean-lexer tokenizer

- **Tokens:** `lvr/leanlex.py` (lossless), a closed identifier vocabulary of ≤ 16k entries, a compositional fallback (split on `.` and `_` into known pieces, then characters), and the existing specials.
- **Fitting:** on the training view only.
- **Prior:** at 5–11M the R-tok result favoured characters (p ≤ 0.004). Its audit expected a reversal above 30M. The lexer also cuts tactic decode steps by about 4.5×.
- **Gate G-tok (§8):** the postponed 42M lexer retrain (director `1f5600af`, run as preregistered) decides between the lexer and characters at 200M.
  - **Rule:** use the lexer if D8-42M-lex − D8-42M-char ≥ −1 point on miniF2F Valid (pooled over seeds), else use characters.
  - **If G-tok has not run by freezing:** L200 and D200 both use the lexer, and a char-L200 seed-1 arm is added at +1 pretraining cost.

### 3.2 Premise retrieval (knowledge in an index, not in the weights)

- **Index:** declaration names, plus pretty-printed types truncated to 256 characters, for the pinned Mathlib and any cleared v0.5 sources. Benchmark-linked items are excluded by the contamination screen.
- **Retriever:** a 20M bi-encoder (lexer tokens), trained contrastively on (goal, used premises) from traced training proofs, ReProver-style. Premise labels come from the trace's constants per tactic.
- **Use:** the top-16 premises go into a separate 512-token segment before the goal, for both L200 and D200.
- **Gate:** recall@16 ≥ 50% on held-out training-split dev pairs, which are never the dev panel. Otherwise retrieval is dropped and stated.
- **Ablation:** no-retrieval at 42M only (D8-42M), to keep 200M compute for the main arms.

### 3.3 Lemma-proposal supervision (three sources; Programme S)

The action types are tactic and lemma (`have h : T`), with typed action tokens. Supertactics are not used: stage 0 found literal macros cover only about 5% of proofs.

| source | yield |
| --- | --- |
| human stated steps (`have`/`suffices`/`obtain`) | ≈ 12.6k cap-surviving |
| hindsight cuts (stage 0 §4) | ≈ 62k non-trivial, filtered to cuts that shorten the remaining proof or recur across proofs |
| teacher scaffolds (item D) | scaled from the pilot only if the pilot's verified-rewrite yield is ≥ 30% and its lemmas are non-trivial in ≥ 50% of cases; at most 20k rewrites, about 20 GPU-h on Euler RTX Pro 6000s |

**Mixing.** Human : hindsight = 1 : 1 by example count, with hindsight down-sampled (stage-0 proposal). Teacher scaffolds enter only as the ablation in §5.

### 3.4 Search

- **Default:** AND/OR goal decomposition (Programme S stage 1), if S1 is supported. Otherwise S3, with lemma proposals as ordinary tactics (§8, G-S).
- **Unchanged:** the independent cold full-file verifier.

### 3.5 Expert iteration, then RLVR

- **Expert iteration:** the C1 design (adaptive filter, replay, matched control) at 200M, for L200 and D200. It runs only if C1 beat its control.
- **RLVR:** then the C2 design (GRPO base plus whichever System 3 arms C2 supports), only if C2's P0 is supported.
- **Pools:** training-split only, file-disjoint from every protected set.

## 4. Data and unblockers

**Base: LVR-FormalMath v0.4 Mathlib content.**
- 931,060 distinct pairs, identical to v0.3.2.
- About 0.4B lexer tokens per pass **[fix at freeze, measured]**.

**Owner decisions or outcomes that would unblock more data:**
1. **Formalpedia (v0.5).** Rated permissive (Apache-2.0) under the declared-licence policy (director `230f4e2c`), subject to the exporter's exclusions, snapshot alignment and the **contamination comparison**, whose results are due 4 January.
   - **Needed:** the comparison completes with every hit and unresolved candidate excluded, and the frozen v0.5 subset is built. No further owner decision is needed unless the comparison is blocked.
   - **Size:** the private archive holds ≈ 19M distinct raw pairs, about 20× Mathlib, mostly Formalpedia. The cleared count is unknown until step 3 of `230f4e2c`.
2. **Competition-style statement pools** (v0.6 source priority, director `8925c122` item 2): statement-only sources for self-training targets (expert iteration and RLVR). Each needs:
   - the declared licence recorded under the same policy, with autoformalized sets also recording the generator's output terms;
   - the contamination screen (exact and normalized) against miniF2F Valid and Test, PutnamBench and the dev panel;
   - **an owner decision on which named sources to acquire.** That list is not yet set.
3. **AI-generated Formalpedia submissions:** a known gap, recorded as not a blocker (`230f4e2c` §2). No action is needed.

**Contamination is blocking** for every source and every use. Benchmark files stay owner-only and separate from FormalMath.

**Data plan (fixed at freeze):**
- **If v0.5 clears:** pretraining = 1 pass over the cleared Formalpedia pairs plus 4 passes over the Mathlib pairs, with the lemma data mixed at 10% of examples.
- **If v0.5 does not clear by freezing:** see gate G-data (§8).

## 5. Ablations (42M or reduced-step, cheap; descriptive)

All at matched updates:
- the lemma sources: human only; + hindsight; + teacher. At D8-42M, scored on the dev panel and miniF2F Valid at seed 41.
- retrieval against none (D8-42M).
- AND/OR against S3 search at 200M: both scored on the final L200, as a search-only ablation with no extra training.

## 6. Hypotheses (confirmatory set, Holm across M1–M3, α = 0.05 one-sided)

**M1.** L200 (final, after expert iteration and RLVR) at matched inference FLOPs ≥ BFS-Prover-V2-7B on miniF2F Valid.
- **Test:** pooled paired McNemar over problems.
- **Supported:** Δ ≥ 0 and the 90% lower bound > −3 points (non-inferiority margin 3 points).

**M2.** As M1, against Goedel-Prover-V2-8B at matched FLOPs (its pass@8 budget).

**M3.** L200 − D200 at matched unique parameters and the same training stages, on Valid at matched inference FLOPs.
- **Test:** pooled McNemar over the 2 L200 seeds against D200.
- **Supported:** Δ > 0 and p < 0.05.

**Descriptive:**
- L200 − D-F at matched training FLOPs;
- each stage's gain: pretraining → expert iteration → RLVR;
- the lemma-use share in verified proofs;
- the test-time r curve.

**Test.** Run once at the end, for the final checkpoints and both baselines, at the same budgets. Confirmatory for M1–M3 if they are supported on Valid.

## 7. Compute (Euler, ≤ 16 GPUs at once; estimates **[fix at freeze]**)

**Assumptions:** RTX 4090 at ≈ 66 TFLOP/s effective bf16 for training (≈ 40% MFU). Training FLOPs ≈ 6 · N_eff · tokens, with L200 at r̄ = 4 giving N_eff ≈ 394M.

| stage | estimate |
| --- | --- |
| tokenizer, retriever index and training | ≈ 50 CPU core-h + ≈ 5 GPU-h |
| teacher scaffolds (if G-D passes) | ≈ 20 GPU-h (Pro 6000) |
| **pretraining, L200, per seed** | Mathlib-only ×4: ≈ 1.8B tokens ≈ 4.3e18 FLOPs ≈ 20 GPU-h. With v0.5 (+≈ 4B tokens): ≈ 1.4e19 FLOPs ≈ **60 GPU-h**. Director bound ≈ 3e19 FLOPs ≈ **130 GPU-h** |
| pretraining, D200 | ≈ 0.4× L200 ≈ 25–55 GPU-h |
| pretraining, D-F | ≈ L200 ≈ 60–130 GPU-h |
| expert iteration (C1 design), L200 and D200 | per-search cost ≈ 3–5× the 42M rate (small models are latency-bound) ≈ 60–100 GPU-h per model; CPU ≈ 200 core-h per model |
| RLVR (C2 design), L200 and D200 | ≈ 100–200 GPU-h per model; CPU ≈ 1,000 core-h per model |
| baselines in our harness | BFS-Prover pilot already budgeted (≤ 30 GPU-h); Goedel-Prover-V2-8B pass@8 on Valid + Test (488 × 8 whole-proof samples of up to 32k tokens) ≈ 30–60 GPU-h (vLLM, Pro 6000) |
| matched-FLOP evaluation curves | ≈ 2e18 FLOPs per configuration at ≈ 10% inference MFU ≈ 35 GPU-h per configuration × ≈ 4 ≈ 140 GPU-h; Lean CPU ≈ 1,000 core-h |

**Totals:**
- **Full programme** (L200 × 2, D200, D-F, expert iteration and RLVR for L200 and D200, baselines, evaluation): **≈ 800–1,300 GPU-h** and **≈ 3,000–4,000 CPU core-h**. At 16 GPUs that is about 3–5 days of wall time over about 2 weeks with queues.
- **Minimum viable path:** L200 seed 1 and D200 seed 1, v0.5 data, expert iteration only, the BFS-Prover comparison only. **≈ 300–400 GPU-h.**

**Draft caps:** ≤ 1,300 GPU-h and ≤ 4,000 CPU core-h, with a stop at every stage boundary for a report.

## 8. Decision gates before any 200M compute (and what would cancel or reshape the run)

| gate | source | cancel or reshape rule (fixed now) |
| --- | --- | --- |
| **G-data** | v0.5 contamination comparison and freeze (`230f4e2c`) | **This is critical. Programme C found no gain from 42M to 84M on Mathlib-only data:** D8-84M was the lowest arm on Valid and Test at seed 41. So if v0.5 is **not** cleared, M200 pretraining is **cancelled** in its 200M form and reshaped into a data-scaling study at 42M (the same budget for more data, when it clears). If v0.5 clears, go ahead. |
| **G-C1** | C1 result (C1 prereg §4) | If C1 does not beat its control, drop expert iteration at 200M, and RLVR starts only if C2's own gate passes. If C1 does beat it, keep §3.5. |
| **G-S** | Programme S stage 1 (S1) | If S1 is supported, AND/OR is the default search and the lemma action is primary. If it is not, use S3, keep the lemma action only if stage 2 (S2a or S2b) supports it, and report the lemma sources as an ablation. |
| **G-pilot** | BFS-Prover-V2-7B calibration pilot (`de5fdff7`) | If BFS-Prover solves ≥ 3× our best 42M cell on Valid at its own budget, M1 is out of reach for a 5× model scale-up with about 20× less inference compute. Reshape M1 into a curve report (solves against FLOPs) with no non-inferiority claim, and say so before training. If the gap is < 3×, keep M1 as stated. |
| **G-tok** | 42M lexer retrain | Lexer or characters, per §3.1. |
| **G-depth** | 42M depth curriculum, if it reports first | Sets r̄ (§2). If H-D3 fails (drift at depth), keep r̄ ≤ 8, and L200 tests weight sharing at modest depth, stated as such. |
| **G-D** | item D pilot | Teacher scaffolds scaled or not, per §3.3. |

**Order after the gates:**
1. tokenizer, retriever and data;
2. pretraining: L200 s1, D200 and D-F in parallel, then L200 s2;
3. the 42M ablations (§5) in parallel;
4. expert iteration;
5. RLVR;
6. baselines and evaluation curves (Valid);
7. analysis;
8. Test.

Report at every stage boundary.

## 9. Limits and reporting

- **Never training data:** miniF2F, PutnamBench and the dev panel.
- **Public git:** aggregates only. No release of weights or data without a separate owner decision.
- **Records:** aggregates in `reports/prover_euler/STATUS.md`. Science writes the analysis in `reports/science_v2/programme_m200/`.
- **Citations to verify at freezing:** BFS-Prover-V2 (arXiv 2509.06493), Goedel-Prover-V2 (arXiv 2508.03613), ReProver/LeanDojo, Geiping et al. (2025) and Bansal et al. (2022). None is used as evidence here.
