# Programme C: the historical Science corpus, how to reconstruct it, and the exposure decision (22 Dec 2026)

> **22 December owner amendment · [Programme C evaluation v2](../../handoff/notes_from_director/2026-12-22_programme_c_evaluation.md).** Historical Mathlib reservations and the fixed 710-problem endpoint below are superseded for Programme C. Recount the full eligible snapshot and assess a chronological panel before freeze. Keep miniF2F and PutnamBench quarantined.

The machine-readable numbers are in `corpus_measurements.json` (`scripts/pc_corpus_measure.py`, about 30 CPU-s).
All counts here are aggregates.

## 1. Provenance and pins (for independent reconstruction)

| Item | Value |
|---|---|
| Lean toolchain | `leanprover/lean4:v4.37.0-rc2` |
| Mathlib | `0c200c9b54fe785fbaeea52be8f47c60245788bc` (input rev v4.37.0-rc2); manifest at `/tmp/lvr-spongn/lean/prover/lake-manifest.json`, reproduced by `scripts/setup_lean.sh` |
| Mathlib dependencies | batteries e8e5cbcd, aesop b6c08e4a, Qq 7a1919c7, proofwidgets 5ba14dbf, plausible 10a034bc, LeanSearchClient ea7f49df, importGraph 8ed31b17, Cli ede83ee5 |
| REPL | leanprover-community/repl at `7cd717a51e67c03a812db605c9a3478b3c1d6bce` (same toolchain) |
| Tracer | `scripts/trace_mathlib.py` (commit 3c8db3c and later). One REPL per file, file mode, `{"path": ..., "allTactics": true}`, timeout 900 s. Each record is a tactic invocation with its pretty-printed goals-before (`goals`), source text (`tactic`), position, used constants, the enclosing declaration (backwards regex scan for theorem / lemma / example / instance / def / abbrev) and `first` (first tactic of its declaration). 8,743 Mathlib files traced. |
| Dataset builder | `scripts/mathlib_dataset.py` (commit 619580c). It only re-records traces; it does no text filtering. |
| Split | file-level: `sha1(module path) % 100` gives train < 90, dev < 95, test otherwise. 6,999 / 376 / 347 files; 524,110 / 29,862 / 27,902 records. |
| Loader (training) | `train_tacgen.load("train", "auto")`. Drops empty tactics, empty goals and tactics longer than 192 characters, then `.strip()`s the tactic. No deduplication. |
| Tokenizer | characters. The alphabet is every character with ≥ 20 occurrences in train goals and tactics (433 symbols, ids 4–436); PAD 0, SEP 1, EOS 2, UNK 3. UNK rate 7.5e-7 per character. |
| Encoding | the last 1,200 goal characters, then SEP, then tactic characters, then EOS. The loss is on the positions that predict the tactic characters and EOS. |
| File hashes (sha256) | train.jsonl.gz `7e11f9f0…48f0`; vocab.json `53456dbb…e957`; dev_theorems.jsonl `ebb0e54a…3100`; dev panel p2_dev800.jsonl `030b0eef…065b5a` |

**Note on `allTactics`.** It returns **every** tactic invocation, including invocations nested inside other
tactics: the inner `simp` of a `have … := by simp`, or the steps inside a `·` focus block. The same source text can
therefore appear both as part of a container tactic and on its own. This is the historical task as C0 trained it.
The reconstruction should reproduce it, not "clean" it, or the comparison to C0 breaks.

**Formal-only screening.** The historical pool has no comment or prose filter. 2,634 of 504,596 pairs (0.52%)
contain `--` or `/-` in the tactic text; 30,467 (6.0%) are multi-line. There are no `sorry`, `admit` or
`native_decide`. The reconstruction should:
- remove comment spans inside tactics (not the whole pair);
- record how many pairs this changes.

**Exposure caveat.** It is documented in `../exposure_register.md`, and the director's rule says the Track C
reserves are **not** automatically independent of this training frame. The 710-theorem panel is a subset of the
dev split, whose files are disjoint from train by the hash rule. The locked test and miniF2F-test stay closed.

## 2. Measurements (historical pool, as the C0 trainer saw it)

| Quantity | Value |
|---|---:|
| raw train records | 524,110 |
| **usable pairs** (C0 `n_train`) | **504,596** |
| dropped (empty, or tactic > 192 characters) | 19,514 |
| unique (goal, tactic) pairs | 499,022 (5,574 duplicate records; maximum multiplicity 42) |
| unique goals / unique tactics | 492,832 / 317,659 |
| files / declarations | 6,996 / 113,353 |
| UTF-8 bytes: goals (untruncated) / tactics | 194.8 MB / 21.8 MB |
| goal characters: mean / p50 / p90 / p99 / max | 340 / 256 / 669 / 1,478 / 12,984 |
| goals truncated at 1,200 | 2.0% |
| tactic characters: mean / p50 / p90 / p99 / max | 41.4 / 32 / 91 / 169 / 192 |
| sequence positions (goal ≤ 1,200, plus SEP, tactic, EOS): mean / p50 / p90 / p99 / max | 373 / 301 / 721 / 1,244 / 1,394 |
| non-padding positions per pass | 188.0 M |
| supervised tactic characters including EOS, per pass | 21.41 M |

**C0 exposure** (30,000 steps × 64, drawn i.i.d. with replacement):
- example draws: 1.92 M, or 3.81 passes-equivalent;
- 2.2% of pairs were never drawn; draws per pair ranged from 1 to 15 (mode 3);
- supervised characters: 81.4 M;
- **padded positions: 2.34 G, against 0.72 G non-padding. Padding efficiency is 31%**, because the historical
  `batchify` pads every batch to its longest sequence and there is no length bucketing.

**Implication for cost.** The engineering estimate (1.92 M exposures × 512 padded positions = 0.98 G positions per
fit) is:
- 2.4× **below** the historical padded cost (2.34 G);
- 1.4× **above** a bucketed cost (0.72 G).

Budgets must state which batching is used. Length-bucketed batching is recommended for all arms, provided
normalization is unchanged (objections O3).

## 3. Four shuffled passes: critical review

**Proposal under review:** four deterministic shuffled passes, checkpoints at passes 1, 2 and 4.

**Evidence:**
- **C0 at 5M** (3.8 passes-equivalent with replacement): dev NLL per character was still falling at the end for
  every arm.
  - D4: 0.639 → 0.622 → 0.619 at 20k, 25k and 30k steps;
  - D8: 0.621 → 0.603 → 0.605;
  - R-LN: 0.617 → 0.598 → 0.592.
  - So there was no overfitting at 5M, though the cosine tail makes the last 5k steps a small change.
- **At 42M** with the same data, the supervised signal per parameter falls about 8×. C0 saw about 16 supervised
  characters per parameter; four passes give **about 2 per parameter at 42M and about 1 at 84M**. The regime is
  data-constrained. Memorization on the duplicated, closely related Mathlib goals is plausible, especially for
  D8-84M.
- **Literature.** Muennighoff et al. (2023, *Scaling data-constrained language models*) find that up to about 4
  epochs of repeated data are nearly as useful as fresh data, with value decaying after that. At large
  parameter-to-token ratios, though, the loss-optimal number of epochs falls.
- **Prior project evidence.** Track D E53: the larger model had better loss but changed strict completions by −15
  and +5 across seeds. E59: lower lr improved verified outcomes while worsening loss. **Loss is not the endpoint.**

**Recommendation:**
1. **Keep 4 passes as the primary endpoint.** It matches C0's exposure, so the 5M → 42M comparison is
   exposure-matched in passes. It is also defensible from the literature.
2. **Do not select the pass per arm.** That would be architecture-dependent early stopping chosen on outcomes.
   Pass 2 is a pre-declared secondary endpoint for **all** arms, evaluated with the same search protocol only if
   resources allow.
3. **Pre-declare an overfitting flag:** tuning-set NLL at pass 4 more than 0.01 nats per character worse than at
   pass 2 in any arm. Report the flag; it does not change the endpoint.
4. **Fix the schedule length to the corpus,** not to steps: `steps = ceil(4 · N / 64)` with the cosine over all
   four passes. Checkpoints at passes 1 and 2 are mid-schedule (the lr is still high). Say so wherever they are
   reported.
5. **Keep everything else out of this comparison:** EI, teacher data, retrieval and BPE pretraining (agreed).
