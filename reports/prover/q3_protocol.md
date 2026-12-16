# Q3 protocol: oracle-premise diagnostics and the pointer-generator tactic model

Frozen 16 Dec 03:17 CET, before any Q3 training or search. Plan: `plan_review3.md`. The
prioritisation rule fired on the v1 k = 8 results (premises did not help).

## Pre-analysis that shaped the design (train split, 1/4 sample of atomic records)

- **Closed templates cover too little.** After abstracting premise and hypothesis slots, the top 1,000 templates
  cover only 39.6% of atomic tactics (49k distinct templates). A closed template set is therefore replaced by a
  copy mechanism: the char decoder may emit a whole name in one pointer step.
- **The v1 context usually lacked the needed premise.** For records with labels, all gold premises are in the
  retrieved top-8 for 23.5% of records, top-16 for 35.9% (the v1 context) and top-32 for 51.5%. The pointer model
  therefore uses K = 32.

## Q3b model, `scripts/train_ptrgen.py`

- **Context:** goal, tail-truncated to 800 chars, then `⊣`, then the top-32 retrieved names (`ret_v0`, the
  declaration itself excluded), then up to 24 local hypothesis names.
- **Targets:**
  - A labelled premise that is among the candidates and written unambiguously is copied as its full name, which
    is valid Lean regardless of open namespaces.
  - Ambiguous resolutions are spelled.
  - Local hypothesis roots are copied.
  - Everything else is spelled char by char.
  - Copied-name chars after the pointer step carry no loss.
- **Model:** `train_tacgen` backbone (d320, L4, h8, ffn1280) plus two d×d/2 pointer projections. 5.07M + 0.20M
  parameters (disclosed, +4%).
- **Arms:** `ptr_atomic` (strict atomic) and `ptr_auto`. Seed 1; 30k steps; bs 64; lr 3e-4; warmup 1000. All
  identical to v1.

## Searches (identical to the v1 primary protocol)

- All 4,680 top-level test theorems; best-first; k = 8; temperature 1.0; 32 expansions; 120 s; 10 s per tactic.
- File-level verification; strict atomic filter on the atomic track.
- **Compared with:** v1 atomic + premises 18, v1 no-premises 17, v0 atomic 21 strict; v1 auto 143, v0 auto 145.

## Q3a oracle-premise diagnostics (upper bounds; never reported as prover results)

1. **Teacher-forced** (`scripts/diag_oracle_premises.py`, 2,000 dev records with labels): contexts none /
   retrieved / oracle (gold first, then retrieved fill, shuffled), for tg_atomic_v1, tg_atomic_v1np and tg_auto_v1.
2. **Search with oracle premises,** all 4,680 test theorems, k = 8:
   - `tg_atomic_v1`;
   - `ptr_atomic` (gold premises put first among its 32 candidates).

   Gold = the union of labelled theorems over all tactics of the human proof of the declaration.
3. **Reading:**
   - oracle ≫ retrieved: retrieval-limited, then Q2 is next;
   - ptr ≫ char-level at equal context: generation-limited, and pointer filling is the fix;
   - both small: the bottleneck is elsewhere (tactic structure, search).

## Overlap disclosure

Pointer-model training starts while the v1 k = 32 secondary searches finish (GPU shared). This does not affect
v1 k = 8, the primary result, which finished before.

**Amendment, 16 Dec 03:25 (implementation, before any result).** The first launch crashed: contexts reach
~3,300 tokens, which exceeds the RoPE position buffer. The buffer now has a proven upper bound (`ctx_maxlen`).
Candidate names longer than 160 chars (premises) or 40 chars (locals) are dropped; such names are rare. Nothing
else changed.

**Amendment, 16 Dec 05:25 (efficiency, before any result).** Padding to the longest context (up to ~3,300
tokens, mean ~1,140) made training take ~1.2 s per step under GPU sharing, i.e. > 10 h per arm. Both arms now use
**length bucketing**: 16 × bs examples are drawn uniformly at random as before, sorted by length, cut into 16
batches, and the batches are shuffled. The data distribution and the number of examples are unchanged; only
batch composition changes. The first `ptr_auto` run (~2 h, no evaluation reached) was stopped by me and
restarted from scratch.

**Scheduling note, 16 Dec 10:20 (no protocol change).** ptr_auto trained 30k steps (final dev pointer accuracy
0.364; 57% of labelled gold premises are in its candidate set). Q3 searches start when the running Q2 pair finishes
(~12:15), with 8 shards per arm. The pairs run concurrently:
1. ptr_auto + oracle tg_atomic_v1;
2. ptr_atomic + oracle ptr_atomic, after ptr_atomic finishes training.
The GPU is shared with ptr_atomic training and Q1 runs, as in v1 k = 32. Timeouts are reported per arm.

**Bug fix, 16 Dec 11:25 (Q3a diagnostic).** `train_tacgen.greedy_batch` left-pads prompts, but TacGen had no padding
mask, so batched greedy decoding attended to PAD tokens. After the fix, batched and single-example decoding agree
on 15/16 examples (one bf16 tie).
- **Unaffected:** search (`Policy.sample` decodes k copies of one goal, so there is no padding), training, and all
  teacher-forced NLL numbers.
- **Affected:** the diagnostic's greedy columns (`em`, `greedy_uses_gold`) and the logged `dev_em100` in training
  logs. Neither is used for selection or in any report.
- The NLL columns of the first run stand. The greedy columns are rerun after ptr_atomic training. The first file
  is kept as `diag_oracle_premises_v0_greedybug.json`.

**Q3a teacher-forced result (valid; 2,000 dev steps with ≥ 1 gold premise).** Mean NLL per character on the
premise-name characters inside the tactic, with no / retrieved / oracle (gold first, shuffled) premises in context:

| policy | none | retrieved | oracle |
|---|---|---|---|
| tg_atomic_v1 | 0.848 | 0.536 | **0.294** |
| tg_auto_v1 | 0.798 | 0.525 | **0.291** |
| tg_atomic_v1np (trained without premises) | 0.559 | 0.693 | 0.538 |

- The premise-trained models use the context strongly when it contains the right names: oracle roughly halves
  the NLL against retrieved.
- tg_atomic_v1np, without context, is about as good on premise characters as v1 with retrieved context (0.559 vs
  0.536). Retrieval as currently done adds nothing to what the model already memorised. The headroom is in
  retrieval quality (oracle 0.29), which supports Q2.

**Q3 result 1, 16 Dec 13:45: oracle-premise search, tg_atomic_v1** (k = 8, all 4,680, same protocol as v1 k = 8).

| context | verified |
|---|---|
| none (tg_atomic_v1np) | 17 |
| retrieved (v1 primary) | 18 |
| **oracle (gold premises first among 16)** | **21** |

- Oracle vs retrieved: 13 theorems gained, 10 lost (search noise is of the same order). 120 s timeouts: 14 vs 22.
- **Reading:** even perfect premises lift the char-level atomic policy by only about 3 theorems. This is consistent
  with the teacher-forced diagnostic: the model's lemma-name likelihood improves, but its proposals rarely become
  premise-using tactics that close goals. The pointer model (copying names) is the next test.

**Q3 result 2, 16 Dec 14:35: pointer generator, +automation track** (ptr_auto, k = 8, all 4,680).

| policy | verified | strict atomic | 120 s timeouts |
|---|---|---|---|
| char-level v1 + premises (tg_auto_v1, k = 8 primary) | 143 | 7 | 16 |
| **pointer generator (ptr_auto)** | **137** | 7 | 51 |

- ptr vs v1: 35 theorems gained, 41 lost. 17 ptr proofs are outside portfolio + grind. 3 were REPL-solved but
  rejected by the file check.
- **No gain from pointer copying at this scale.**
- Caveats:
  1. 3× more timeouts. The 32-name candidate context makes each policy call slower, and the search ran under
     heavy GPU contention, with 3 shards crashing and resuming.
  2. Only 57% of gold premises are among the 32 candidates.
- Matched-time comparisons are not possible here. The atomic pointer arm and its oracle variant follow.

**Q3 result 3, 16 Dec 19:40: pointer generator, atomic track** (ptr_atomic, k = 8, all 4,680; plain retrieved context and oracle context).

| policy, atomic track | retrieved | oracle |
|---|---|---|
| char-level, trained without premises (tg_atomic_v1np) | 17 (no context) | – |
| char-level (tg_atomic_v1) | 18 | 21 |
| **pointer generator (ptr_atomic)** | **19** | **24** |

Paired comparisons, exact McNemar on the theorems gained and lost:

| comparison | gained / lost | p |
|---|---|---|
| ptr vs char-level, retrieved | 10 / 9 | 1.00 |
| ptr oracle vs ptr retrieved | 13 / 8 | 0.38 |
| ptr oracle vs char-level oracle | 17 / 14 | 0.72 |

- 8 ptr_atomic proofs are found by neither char-level atomic arm. 2 ptr_atomic proofs (6 with oracle context) are outside portfolio + grind.
- Clock-cut theorems (contention audit definition, m4_results.md): 83 retrieved and 105 oracle, against 26 for v1_atomic_k8. At this solve rate (~0.4%) that is worth fewer than 1 proof.
- The verified proofs are short structural scripts (`rfl`, `ext`/`cases`/`rintro`, occasionally `exact ⟨_, rfl⟩`); premise-using steps are rare even with oracle context.

## Q3 conclusion (answers the owner's Q3)

1. **Oracle premises:** the gap to perfect retrieval is real in likelihood (premise-character NLL 0.54 → 0.29) but small in proofs. Oracle context gives +3 (char-level) and +5 (pointer) theorems out of 4,680, and neither difference is significant.
2. **Pointer-based argument filling:** at ~5M parameters it matches character-level generation (19 vs 18 atomic, 137 vs 143 +auto); it does not beat it. Copying names solves the spelling problem but not the problem of choosing a useful step.
3. **Bottleneck:** at this scale the atomic Mathlib bottleneck is choosing the step (tactic structure and which goal decomposition to apply), not naming premises. Better retrieval (Q2) helps the likelihood, but by these numbers it cannot move proof counts by more than a few theorems on its own. This supports moving to learned micro-strategies (proposal_micro_strategies.md) and keeping Q2 as a supporting track rather than the main lever.

**Q3a greedy columns, rerun with the fixed greedy_batch (16 Dec 22:25; n 2,000 dev records).** Each cell gives greedy uses a gold premise / exact match:

| policy | none | retrieved | oracle |
|---|---|---|---|
| tg_atomic_v1 | 0.7% / 0.05% | 7.2% / 0.2% | 13.3% / 0.4% |
| tg_auto_v1 | 1.4% / 0.05% | 6.3% / 0.15% | 13.9% / 0.1% |
| tg_atomic_v1np | 6.1% / 0.65% | 1.7% / 0.05% | 1.9% / 0.05% |

Oracle context doubles how often the greedy tactic names a gold premise (7% → 13–14%). Exact-match tactics stay below 0.5% in every setting. This matches the search result: the premise is named more often, but the rest of the tactic is rarely right.
