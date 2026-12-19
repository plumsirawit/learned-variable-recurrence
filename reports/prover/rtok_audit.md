# R-tok audit: what representation infrastructure exists, and what a Lean-native lexer buys (18 Dec 2026 19:59 CET)

Owner priority (18 Dec, evening): a deterministic, mathematically native tokenization and representation protocol for Lean proving. This file is step 1, the audit plus first measurements. The experiment protocol comes next (rtok_protocol.md).

## 1. What is implemented (code audit)
| component | file | what it does | reusable? |
|---|---|---|---|
| char-level policy (v1, P2) | scripts/train_tacgen.py | Decoder-only Transformer (d320 L4 h8, RoPE, ~5M). Sequence = last 768 goal chars + SEP + tactic chars (≤192) + EOS. Vocab = chars with count ≥20 (global vocab.json); loss on the tactic only. Optional retrieved premise names appended after "⊣". | Yes: the reference backbone and training loop. The tokenizer is the only part to swap. |
| pointer generator (Q3b) | scripts/train_ptrgen.py | Same backbone plus pointer head over [chars ∪ K=32 retrieved premise names ∪ local hypothesis names]. A copied name is forced character by character. | Partly: candidate construction and pointer loss are reusable. Its result: atomic 19 vs 18 (char), +auto 137 vs 143, **no significant difference** (harness v1). |
| retrieval | scripts/train_retriever.py, retrieve_premises.py, premise_bm25.py | Dense goal→premise retriever over 445k constants (dev R@10 ≈ 18, R@64 ≈ 37); BM25 baseline; accessibility filter. | Yes: candidate set for pointers. |
| premise labels / local names | scripts/premise_labels.py (local_names) | Parses hypothesis names from pretty-printed goals; labels premises used by human tactics. | Yes. |
| tactic classes | scripts/mathlib_dataset.py (MD.AUTO, cls_of, head_of) | Atomic / automation / other classes by tactic head. | Yes: atomic vs +auto tracks. |
| macro mining | scripts/macro_mine_mathlib.py | Tactic n-gram templates. Closed templates cover too little (top 1,000 → 40%). | Diagnostic only. |
| Lean-side parsing | — | **None.** No Lean lexer, parser, syntax tree or elaborated-expression export existed before this audit. Goals and tactics are pretty-printed strings. | — |
| open-checkpoint tokenizers | /tmp/lvr-spongn/models/* | Qwen-family BPE (BFS-Prover-V2-7B, Goedel-Prover-V2-8B); `tokenizers` is present in venv_vllm only. | Learned-subword control can be trained with `tokenizers`. |

**New:** `lvr/leanlex.py`, a deterministic, total, lossless Lean lexer.
- **Token classes:**
  - ID: dotted identifiers, «guillemets», Greek, math-alphanumerics;
  - NUM;
  - STR;
  - FIELD (`.1`);
  - HYG (hygiene marker `✝¹`, split from `inst`);
  - NL with indentation;
  - SP;
  - SYM: a longest match from a fixed table of Lean/Mathlib operators, otherwise one codepoint.
- **Not yet handled:** notation that is extensible per file. It falls back to single-codepoint SYM, which is lossless but not "native".

## 2. First measurements (train split, 200k (goal, tactic) records; CPU)
| | chars: median / p90 / p99 | lexer tokens (no SP): median / p90 / p99 | chars per token |
|---|---|---|---|
| goal | 273 / 711 / 1,621 | 97 / 244 / 534 | 2.88 |
| tactic | 32 / 105 / 392 | **6 / 23 / 103** | **4.45** |

- **Round trip.** Lossless on all 400k strings.
- **Context coverage.** 8.4% of goals exceed the v1 768-char window. 8.9% exceed 256 lexer tokens and 1.2% exceed 512.
- **Decoding cost.** Tactics need about 4.5× fewer autoregressive steps. This is the main inference-cost lever, since generation dominates GPU time in search.
- **Token mix.** ID 13.1M, SYM 10.5M, NL 2.6M, HYG 0.9M, NUM 0.4M. There are 224 distinct SYM.
- **Identifier vocabulary.** 101,837 distinct IDs. A top-V closed vocabulary covers this share of ID tokens:

| V | 1k | 4k | 16k | 32k | 64k |
|---|---|---|---|---|---|
| coverage | 84.7% | 92.7% | 97.6% | 98.9% | 99.7% |

  The rest needs a compositional fallback: split on `.` and `_` into known pieces, then characters. Pointers to local and retrieved names are a third route.
- **Spacing.** Model streams drop SP tokens, so detokenization needs a deterministic spacing rule or a 1-bit "space before" attribute. This is to be measured (exact round-trip rate of the rule) before training.
- **Embedding parameters.** A 16k-ID + 1k-piece vocabulary at d=320 is about 5.8M embedding parameters, comparable to the whole v1 model (~5M). Matched-parameter comparisons must count them, or tie input and output embeddings and factorize; this is reported both ways.

## 3. Proposed intervention ladder (each vs char-level v1 and a learned-BPE control; transformer backbone fixed)
1. **L (lexical):** leanlex tokens; identifiers from a closed top-V vocabulary plus compositional pieces as fallback; no pointers.
2. **L+C (identifier classes):** explicit local / bound / hygienic / constant / numeral classes. Local names are canonicalized to slots (h₁…) and mapped back at decode time.
3. **L+P (pointers):** copy of local hypotheses and retrieved premises as single tokens (reuses Q3b candidates).
4. **L+S (structure):** tactic head, then arguments decoded as fields.
5. **L+G (grammar-constrained decoding):** forbid syntactically impossible continuations at inference only (no retraining).

- **Shared settings.** Same data, steps, and lr grid (symmetric). Dev = v2 harness on dev800. Primary outcome = verified proofs.
- **Diagnostics.** Applicability, NLL per character (comparable across tokenizations), throughput, Lean calls, wall time. Matched-parameter and matched-FLOP versions are reported.
- **Order.** L and BPE first, because the cost argument is strongest there. P and C only if L ≥ char. G is cheap and can be tested on any model.

## 4. Risks and caveats
- Shorter sequences do not guarantee better decisions. Q3b already showed that copying names alone did not help on v1.
- Rare identifiers in a closed vocabulary could be harder than spelling them. The compositional fallback and pointers address this, and it is measured by OOV rate on dev.
- Pretty-printed goals are not the elaborated term. Syntax-tree or Expr representations need a Lean-side export; this is deferred until the lexical result is known.
- The comparison is confounded by harness v1 → v2. All arms, including the char-level reference, are re-evaluated under v2.

## 5. Tokenizer build results on the real training strings (18 Dec 2026 20:33 CET; scripts/build_rtok.py, lvr/rtok.py)
Strings are as the model sees them: goal + "⊣" + 16 retrieved premise names, and the tactic. Measured on 20k dev pairs.

| tokenizer | vocab | tactic tokens (mean / p90) | chars per tactic token | goal tokens (mean) | goals > 416 tokens | exact round trip (tactic / goal) | enc+dec time per pair |
|---|---|---|---|---|---|---|---|
| char (v1) | ~1k | 41.5 | 1.0 | 887 (16.8% > 1,200 chars) | – | – | – |
| lex16 (closed top-16k IDs, B<…> char spelling) | 19.1k | 18.9 / 45 | 2.20 | 412 | 39% | 99.96% / 99.6% | 0.53 ms |
| lex4 | 7.1k | 20.6 / 48 | 2.02 | 440 | 44% | 99.96% / 99.6% | 0.54 ms |
| **seg16** (top-8k IDs + 8k deterministic segments) | 17.8k | **14.8 / 34** | **2.81** | 294 | 13% | 99.96% / 99.6% | 0.51 ms |
| seg4 (2k IDs + 3k segments) | 6.8k | 17.0 / 39 | 2.44 | 327 | 20% | 99.96% / 99.6% | 0.58 ms |
| bpe16 (learned byte-level BPE) | 16k | 14.6 / 33 | 2.84 | 278 | 11% | 100% / 100% | 0.60 ms |
| bpe4 | 4k | 16.1 / 36 | 2.59 | 306 | 15% | 100% / 100% | 0.60 ms |

**Finding: a closed vocabulary of whole identifiers does not work for tactics.**
- In lex16, 57% of tactic tokens are spelling: segment and character fallback plus B</B> markers.
- Lemma names in tactics are long-tail and file-specific; for example, `degree_eq_natDegree` and `mem_affineSpan` are out of vocabulary on dev.
- The 4.5× compression measured in section 2 counted each identifier as one token, which is only possible with an open vocabulary.

**Fix: deterministic segmentation (seg mode).**
- Every out-of-vocabulary identifier splits at fixed boundaries: `.`, `_`, CamelCase words, lowercase runs, digits, sub/superscripts and primes. Pieces are glued with a continuation marker, and characters are the last resort.
- seg16 then matches learned BPE16 on length (14.8 vs 14.6 tactic tokens; 294 vs 278 goal tokens) with **zero** character spelling.
- So a learned merge procedure buys essentially no extra compression over Lean-aware deterministic segmentation. Whether the *boundaries* help learning is what stage 1 tests.

**Lossless status.**
- 99.96% of tactics and 99.6% of goals round-trip exactly. The residue is rare characters below the min-count cutoff (mapped to UNK) and runs of several spaces.
- Before training, we will add a byte fallback for UNK so the round trip is 100%; the space-run loss stays and is reported.
- Our own bug, fixed: a first-character fallback was decoded as a symbol, which broke spacing.

**Revised stage-1 arms** (rtok_protocol.md is updated accordingly):
- C (char);
- **S16 (seg16), the native arm**;
- B16 (bpe16), the learned-subword control;
- S4 and B4, the near-total-parameter-matched pair.

lex16 and lex4 are dropped and kept as a negative result: a closed identifier vocabulary costs more tokens than BPE.

## 6. Stage-1 training NLL and where the gap is (2026-12-19 01:39 CET)

Setup: +auto, ret_v0 premises k16, 30k steps, bs 64, TacGen d320 L4. The metric is dev_nll_char (total tactic NLL / (chars+1))
on the fixed 2000-example dev sample.

| arm | lr 1e-4 | lr 3e-4 | lr 1e-3 |
|---|---|---|---|
| C (char, goal_max 1200) | 0.676 | **0.631** (tg_auto_v1) | running |
| S16 (seg, 17.8k vocab, goal_max 416) | 0.772 | 0.695 | running |
| B16 (BPE 16k, goal_max 416) | 0.763 | 0.681 | running |

Context coverage is matched. The goal+premise context is truncated in 16.7% (C), 13.1% (S16) and 11.5% (B16) of
examples. Identifiers in the tactic that occur in the full context remain visible after truncation in 99.0%, 99.3% and
99.4% of cases.

**NLL by lexical class** (scripts/rtok_nll_by_class.py --attach). Each token's NLL is spread over the characters it
decodes to, and whitespace is attached to the following lexeme, so spaces carried inside subword tokens do not distort
the split. Values are nats per character at lr 3e-4:

| class | char share | C | S16 | B16 |
|---|---|---|---|---|
| ID_new (identifier not in context) | 57.2% | **0.633** | 0.670 | 0.648 |
| ID_ctx (identifier occurs in goal/premises) | 26.7% | **0.556** | 0.743 | 0.704 |
| SYM | 13.3% | 0.790 | **0.746** | 0.812 |
| EOS | 2.3% | 0.394 | **0.354** | 0.366 |
| NUM | 0.3% | 1.131 | **1.013** | 1.054 |

Reading:
- About 70% of the char advantage over S16 comes from identifiers copied from the context: 0.267 × 0.187 ≈ 0.050 of
  the 0.064 nats/char gap.
- The subword models are as good or better on symbols, numerals and stopping. New identifiers are close.
- Context visibility is equal, so the deficit is in copying. A character model can copy an identifier
  character by character through attention. A 16k–18k-way output layer must learn each identifier piece as a class.
- This argues against a purely lexical fix. It favours the **pointer intervention** on the lexical stream: copy a whole
  identifier span from the goal/premise context, with a fallback to pieces.
- Caveat: one seed, NLL only. Search success decides. Attribution inside multi-lexeme BPE tokens is uniform, which is
  approximate.

## 7. Pointer arm S16P, final (stage 1, post hoc per rtok_protocol Amendment 1; 2026-12-19 06:20 CET)

Same seed, data, steps (30k), batch and lr grid as the plain arms; seg16 tokenizer plus an identifier copy route
(gate + attention over context identifier keys, whole-identifier copy). Its loss is an upper bound on the true NLL
(only canonical paths are summed). Parameters 10.82M (pointer adds 2·d² + d + 1 ≈ 0.2M).

| arm | lr 1e-4 | lr 3e-4 | lr 1e-3 | dev-best |
|---|---|---|---|---|
| C (chars) | 0.676 | 0.631 | **0.609** | 0.609 |
| S16 | 0.772 | 0.695 | 0.697 | 0.695 |
| **S16P** | 0.746 | 0.687 | 0.662 | **0.662** |
| B16 | 0.763 | 0.681 | 0.679 | 0.679 |

Reading:
- The pointer improves seg16 at every lr (−0.026 / −0.008 / −0.035). Dev-best S16P (0.662) beats S16 (0.695) and
  B16 (0.679). It closes about 38% of the S16-to-chars gap (0.086 → 0.053).
- Chars still lead in NLL per character. A dev tactic is 15.9 tokens in S16P vs 43.2 in C, so
  decoding takes ~2.7× fewer steps per tactic. Search success, not NLL, decides; the dev searches (C, S16, B16, S16P) run under the GPU lock.
- Caveat: one seed; S16P was added after the stage-1 freeze (post hoc), so it is labelled as exploratory.

## 8. Stage-1 dev search (710 dev theorems, +auto track, harness v2, restart guard on, GPU alone under the lock; 2026-12-19 07:22 CET)

Each arm uses its dev-best lr; M4 settings (k 8, max_exp 32, max_s 120; no clock cuts).

| arm | verified | candidates | Lean error % | search wall (sum over theorems) |
|---|---|---|---|---|
| C lr1e-3 | **84** | 15.9k | 85.3 | 2,979 s |
| B16 lr3e-4 | 63 | 16.9k | 86.7 | 746 s |
| S16 lr3e-4 | 59 | 13.7k | 88.3 | 509 s |
| S16P lr1e-3 | 73 | 13.6k | 86.8 | 803 s |
| (ref) v1 = C lr3e-4, dev_hv2 | 81 | 19.3k | 84.9 | 4,509 s |

Exact McNemar tests:
- C vs S16: 47 / 22, p = 0.004.
- C vs B16: 36 / 15, p = 0.005.
- B16 vs S16: 29 / 25, p = 0.68.
- C1e-3 vs v1: 31 / 28, p = 0.79.

Reading:
- **Characters beat both subword vocabularies on proof search, significantly.** The search gap is larger than the
  per-character NLL gap suggests. That is expected, because NLL per character multiplies over the tactic length:
  0.086 nats/char × ~43 chars ≈ 3.7 nats per tactic, about 40× lower probability for the gold tactic.
- Subword search runs 4–6× faster in wall time, but it is faster because queues empty sooner: fewer valid children
  (Lean error rate 87–88% vs 85%). It is not faster per useful step. At a matched expansion budget there is no
  accuracy-for-speed trade.
- seg16 (lexical) and BPE are indistinguishable on search, as they were on NLL.
- Loader bug: m4_search dispatched any spec with `ptr` to the Q3 PtrGen policy, so the S16P search crashed. p2_dev.sh
  still wrote DONE, because it had no crash check. Both are fixed: the dispatch now uses PtrGen only when `tok` is
  absent, and p2_dev.sh writes FAILED when any shard logs a Traceback. The re-run is queued under the lock.

S16P result (re-run 19 Dec 08:08–08:15, rc 0, no shard tracebacks):
- S16P vs S16: 35 / 21, p = 0.08. The pointer adds +14 proofs (+24%), not significant at α = 0.05.
- S16P vs C: 20 / 31, p = 0.16. S16P is behind characters, not significantly.
- S16P vs B16: 34 / 24, p = 0.24.
- Union C ∪ S16P = 104 (C alone 84). The arms are complementary.

**Stage-1 conclusion (R-tok).**
- Ranking on both NLL and search: C ≥ S16P > B16 ≈ S16.
- Lexical segmentation by itself does not help. Its deficit is in copying context identifiers. An identifier pointer
  recovers about 40% of the gap on NLL and more than half of it on search (59 → 73 of 84).
- At 10.8M parameters and this data size, there is no reason to leave characters for a lexical vocabulary. The
  pointer mechanism is the transferable piece. Next, in stage 2: a pointer on the character model; a C + S16P
  portfolio; syntax-constrained decoding.
- Caveats: one seed; S16P is post hoc; dev only (no locked test was spent).

## 9. Stage 2 (rtok_protocol Amendment 2), first results (2026-12-19 09:32 CET)

**S2a, budget-matched portfolio** (C k4 + S16P k4 per expansion; 08:37–08:46, rc 0, no tracebacks): **87 verified**.
- vs C alone (84): 30 / 27, p = 0.79. Not better.
- vs S16P (73): 33 / 19, p = 0.07.
- Only 68 of the 87 lie inside the earlier union C ∪ S16P.
- Verdict per the amendment: the portfolio does not beat C at a matched budget.

**Noise caveat (important for every dev comparison).** Between closely related policies, about 55–60 dev
theorems are discordant: C lr1e-3 vs lr3e-4 is 31 / 28, and the portfolio vs C is 30 / 27. Sampling is unseeded,
so a re-run of the same policy differs too. The union of two runs therefore overstates complementarity, and the
"C ∪ S16P = 104" in §8 must not be read as evidence that the arms are complementary. A plain re-run of C is queued
to measure the floor (C ∪ C′ and the C vs C′ discordance). With about 60 discordant pairs, McNemar needs a split
of roughly 40 / 20 (about +20 proofs) to reach p < 0.05 on dev. Smaller effects need the locked test or more seeds.

**S2b (CP) incident.** The first CP training crashed in 15 s: under bf16 autocast, the copy-score code passed
bf16 into a float index_copy. My CPU check had run without autocast. The chain then searched with an empty policy
path, which m4_search treats as the fixed non-learned portfolio; that output is discarded
(dev_rtok_s2_bogus_emptypolicy).
- Fixes: a .float() cast, re-tested under CPU bf16 autocast, including the backward pass.
- Chains now abort when results are missing, and p2_dev.sh skips a missing or empty policy.
- Re-queued (scripts/rtok_s2b_chain.sh): the C noise re-run, then CP training, then the CP search.

**Noise floor measured (2026-12-19 10:29 CET).** A re-run of C lr1e-3 (same weights, settings and theorems) proved **92**, against 84
before.
- The two runs disagree on 19 / 27 theorems (McNemar p = 0.30); their union is 111.
- The union of two runs of the *same* model (111) exceeds C ∪ S16P (104): the "complementarity" reading is noise.
- Pooled over the two C runs (R = 2 vs 1; scripts/rtok_rep_analysis.py, sign-flip permutation): C − S16P +15.0
  proofs, p = 0.035; C − S16 +29, p = 0.0002; C − B16 +25, p = 0.0001; C − portfolio +1, p = 0.94.
- Rank order unchanged: C > S16P > B16 ≈ S16.
- Methodological consequence (rtok_protocol Amendment 3): R = 3 runs per main arm, with a per-theorem permutation
  test. pass@3 is reported separately as a 3× budget number.
- It also matters beyond R-tok. Repeated sampling of the *same* policy adds proofs fast: 84 → 111 with two runs, and
  129 with three runs counting the portfolio run. Search budget and sampling diversity are a strong, cheap lever
  compared with representation changes at this scale.

## 10. S2c pre-analysis: what fails? (2026-12-19 10:29 CET; CPU; Track C round-2 +auto attempts, 260k failed calls, **v1 harness**)
First-line Lean messages, normalised:
- **Harness artifacts, removed by harness v2:** `abortTactic` internal exception 23.6% and "Unknown constant" 18.8%.
  Together about 42%, mostly declarations missing from allTactics states.
- **Parse errors** ("<input>: unknown tactic / expected …"): about 9% of all calls, about 15% of the non-artifact
  failures.
- **Name errors** ("Unknown identifier", invalid field): about 10% of all, about 18% of the non-artifact failures.
- **Semantic failures:** made no progress 7.5%; rewrite pattern not found 3.2%; type mismatches about 5%;
  wrong-shape rcases/cases/ext/intro about 8%; and others.

Implications for stage 2c:
- Grammar-constrained decoding can remove at most the parse class, about 15% of real failures. It cannot touch the
  semantic majority.
- A name-validity constraint is an equally large target: restrict generated identifiers to names that exist in the
  environment, or to context names plus the retrieved premises. The pointer already moves mass toward context names.
- Caveat: this is v1-harness data from the P2 EI-r1 policy. Under v2 the shares should be re-measured with
  failure logging (`dump` plus `log_fail` in m4_search) on one dev run. That is planned as a separate logged run, so the R = 3 repeats
  stay unchanged.

## 11. S2b CP training result (2026-12-19 13:55 CET)
Char model plus the identifier pointer (CP; 5.28M params; same data, steps and lr grid as C). Both runs rc 0, 11.7 ks each
(two concurrent, 9.5 GB each). dev_nll_char (lower is better):

| step | CP 1e-3 | C 1e-3 | CP 3e-4 | C 3e-4 (tg_auto_v1) |
|---|---|---|---|---|
| 5k | 0.773 | 0.782 | 0.793 | 0.811 |
| 15k | 0.656 | 0.658 | 0.670 | 0.681 |
| 25k | 0.617 | 0.612 | 0.627 | 0.637 |
| 30k | **0.612** | **0.609** | 0.624 | 0.631 |

- The pointer speeds early learning but gives no final NLL gain at the best lr (+0.003, within run-to-run noise).
  On chars, the pointer is mostly redundant at convergence: the char model learns to spell context identifiers.
  This contrasts with seg16, where the pointer closed ~38% of the gap to chars (§7).
- The pointer's loss is an upper bound (logaddexp over canonical paths), so this NLL comparison is slightly
  conservative for CP.
- Pick: CP lr1e-3 (lower NLL). The pre-registered decision is by search (Amendment 2/3: CP vs C, R = 3, sign-flip
  permutation test); the search runs are queued.

## 12. Final R = 3 search comparison (2026-12-19 16:20 CET)
See rtok_protocol "Result of Amendments 2–3" for the table and tests. In short: C 87.7 ≥ CP 83.3 (n.s.) > S16P 70.0 (C − S16P p = 0.004).
- **Incidents during this block (fixed; affected runs redone with identical settings):**
  - The CP search crashed at load. m4_search routed every `ptr` run without a `tok` key to the Q3 PtrGen class. It
    now dispatches by checkpoint keys.
  - S16P rep3 hit GPU OOM. Sixteen shards' caching allocators held up to 6 GB each. m4_search now empties the cache
    after each sampling call and retries on OOM.
- **What stopped searches:** the frontier emptied (mean 3 expansions on unsolved theorems). The clock budget never bound.
  The bottleneck is candidate validity, not search time.
