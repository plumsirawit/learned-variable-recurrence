# LVR-Prover v1, stage 3 plan: Mathlib proof traces, splits, premise selection (draft, 14 Dec 22:45)

Status: **plan only**. Stage 3 runs after stages 1–2 give a working prover (owner-forwarded review, 14 Dec 20:55).
Nothing below has been used for training yet.

## 1. What we already have

`scripts/trace_mathlib.py` traces Mathlib files through our own pinned toolchain (REPL file mode, `allTactics`).
The toolchain is Lean 4.37-rc2 with the matching Mathlib, so traces, evaluation and proof checking use one
Lean version. A first pass over Algebra, Data/{Nat, Int, List, Finset}, Logic, Order and NumberTheory gave:

| quantity | value |
|---|---|
| files / files with elaboration errors | 2,295 / 17 |
| tactic records (goal-before, tactic, position, used constants) | 131,751 |
| declarations with tactic proofs | 34,012 |
| goal length (pretty-printed chars) | median 198, p90 515 |
| tactics per declaration | median 2, p90 9 |

Tactic heads:

| tactic | share |
|---|---|
| `simp` | 17.9% |
| `rw` | 16.6% |
| `exact` | 9.9% |
| `have` | 5.5% |
| `simpa` | 4.1% |
| `refine` | 3.8% |
| `obtain` | 3.4% |
| `apply` | 2.9% |
| `ext` | 2.8% |
| `intro` | 2.1% |
| `grind` | 1.8% |
| `lia` | 1.1% |
| … | |

By class: about 58% atomic, 28% automation (`simp`, `simpa`, `ring`, `omega`, `linarith`, `norm_num`, `aesop`,
`grind`, `lia`, …), and 14% other (`let`, `classical`, `by_cases`, `suffices`, combinators). The full
library has since been traced (14 Dec 23:05, 48 processes, 11 minutes): 8,743 files, 124 with elaboration
errors, 581,874 tactic records from 126,682 declarations. Goal length is median 260 and p90 683 characters;
tactics per declaration are median 2 and p90 10. The traces are 67 MB in `/tmp/lvr-spongn/traces`.

## 2. Dataset

- **Source.** Our own tracer, not LeanDojo, LeanTree or Nazrin, so data, evaluation and checking share one
  pinned toolchain. Ideas from those tools are adopted: LeanDojo's *novel-premises* split, LeanTree's
  per-step state decomposition, and Nazrin's atomic-action vocabulary. If our tracer hits a limit
  (term-mode proofs, `·` and `<;>` structure), LeanDojo-style data on a matching Mathlib commit is the
  fallback.
- **Unit.** One record is (goal state before, tactic, its local context, premises named in the tactic text).
  `usedConstants` over-approximates the premises because it includes instances and notation. Premise labels
  are therefore the constants that appear *syntactically* in the tactic text and resolve to theorems or
  definitions.
- **Tracks.**
  - The atomic track trains and evaluates only on atomic-class tactics. Automation steps inside a training
    proof are kept as context but are not targets.
  - The +automation track adds automation heads as actions without arguments, or with a `simp` lemma list.
- **Action representation, extending the stage-1 structured actions:** (tactic template) × (premise pointer(s)
  into a retrieved candidate list) × (local-hypothesis pointers) × (direction or flags). A small text decoder is
  a fallback for term arguments (`use 2 * n`, `refine ⟨_, _⟩`) and is counted separately in results. Stage 4
  (verified distillation) and the "learned state proposal" action (review, 14 Dec 20:40) plug into the same
  `propose`/`verify` interface.

## 3. Splits and leakage audit (frozen before any training)

- **Split by file**, using a hash of the module path: 90/5/5 train/dev/test. A whole file goes to one split, so
  sibling lemmas with near-identical statements cannot straddle train and test.
- **Second test set, novel premises.** Test theorems whose proofs use at least one premise that no training
  proof uses (LeanDojo's idea).
- **Premise availability at test time.** Only declarations that precede the theorem: earlier in the same file,
  or in imported modules. The test theorem itself, and anything after it, is excluded from the retrieval
  library.
- **Leakage audit, reported:**
  - exact and α-normalised statement matches between test theorems and all training goals (any step, not only
    first goals);
  - name matches;
  - near-duplicates (normalised goal-string Jaccard ≥ 0.9 over tokens).

  Flagged test items are removed, and the count is reported.
- **miniF2F.** Statements are checked against Mathlib and the training traces with the same audit. The curated
  slice (algebra and number-theory problems whose statements use only imported definitions) is frozen before
  the first evaluation.

## 4. Premise selection

- **Library:** all theorem and lemma declarations of the imported Mathlib, about 200k.
- **Retriever:** a dual encoder (goal encoder = the policy's state encoder; premise encoder over the pretty-printed
  premise statement). It is trained contrastively on (goal, premise named in the tactic) pairs, with in-batch
  negatives plus hard negatives from the same file and from BM25.
- **Use:** the top-k (k = 64) candidates enter the policy as extra tokens or nodes. The policy *points* to a
  candidate, a structured action as in stage 1, so it never generates a lemma name as free text.
- **Metrics:** recall@{1, 10, 64} on dev; ablation of retrieved premises against an oracle premise.
- **Non-neural premise baselines:** BM25 over statements, and Mathlib's `exact?`/`apply?` as an
  automation-track reference.

## 5. Evaluation (tiers 2–4)

- **Held-out Mathlib test theorems:** proof search from the theorem's initial goal with a fixed expansion and
  time budget, pass@1 search.
- **Curated miniF2F slice, then full miniF2F.**
- **Rules:**
  - atomic and +automation tracks reported separately;
  - Lean automation alone (`aesop`, `simp`, `omega`, `linarith`, `norm_num`, `decide`, singly and as a portfolio)
    as a reference;
  - parameter-matched neural baselines (text transformer) and non-neural ones (BFS with BM25 premises).
- **Re-verification:** every reported success is checked again with `scripts/verify_proofs.py`: the proof is
  written into a fresh `.lean` file and compiled with `lake env lean`.

## 6. Open engineering items

1. **Graph state for real goals.** The stage-1 GR encoder needs an expression tree. Plan: a small Lean
   metaprogram, run through the REPL, that dumps each goal's `Expr` (after `instantiateMVars`) as an
   S-expression with binder and local-hypothesis references. The text encoder works on pretty-printed goals
   from day one.
2. **Proof-structure tactics** (`·`, `<;>`, `case`, `next`). Search works on single goals and focuses the
   first open goal automatically, so these are not actions.
3. **REPL throughput for real goals.** About 120 tactics/s per process for cheap tactics, measured in M0.
   Real `rw`/`exact` with elaboration will be slower; measure before choosing search budgets.

## Update 15 Dec 08:30: dataset, split and leakage audit built (`scripts/mathlib_dataset.py`; no training yet)

**Split rule** (frozen): `sha1(module path) % 100`, with < 90 train, < 95 dev, the rest test.

| split | files with tactic proofs | tactic steps | atomic / automation / other |
|---|---|---|---|
| train | 6,999 | 524,110 | 66.5% / 27.2% / 6.3% |
| dev | 376 | 29,862 | 66.0% / 27.6% / 6.4% |
| test | 347 | 27,902 | 66.9% / 26.7% / 6.4% |

The class mix now counts `by_cases`, `suffices`, `simp_rw`, `split_ifs`, `set`/`let` and similar tactics as atomic,
so it differs from the earlier head-count table.

**Test theorems** (initial goals of `theorem`/`lemma` declarations in test files): 5,298. The leakage audit
compared their normalised initial goals with *all* training goals at any step, and flagged 56 (1.1%): 11 exact
matches and 45 near-duplicates (token-set Jaccard ≥ 0.9). Those 56 are excluded, leaving **5,242** proof-search
targets in `test_theorems.jsonl`; the flagged ones are listed in `test_flagged.jsonl`.

The audit does not yet check the novel-premises test set or miniF2F; both are to follow.

## M4 v0 design (15 Dec 08:35): the first real-goal prover, deliberately minimal

1. **Policy v0.** A decoder-only transformer over characters that generates tactic text from the pretty-printed
   goal: sequence = goal ⟂ tactic ⟂ EOS, with loss on the tactic only.
   - ~5M parameters (d 320, 6 layers), matching the week target.
   - Two training sets: the **atomic track** (atomic-class targets only) and the **+automation track** (all targets).
   - This is the conventional text baseline that the structured-action and graph policy (with premise pointers
     and an Expr export) must beat later. It is not the end design.
2. **Proof states without re-elaborating statements.** Each test file is run in the REPL in file mode with
   `allTactics`, and the session is kept open. The proof state of a test theorem's *first* tactic is its initial
   goal in the correct file context (namespaces, variables, opens, and only earlier declarations in scope).
   Search runs `{"tactic": …, "proofState": id}` from there. The original proof's tactics are never shown to the
   model.
3. **Search.** Best-first over proof states, with k = 8 sampled tactics per expansion. Priority is the cumulative
   log-probability. Budgets: a fixed number of expansions and a wall-clock limit per theorem. Results report
   pass@budget.
4. **Independent verification.** The found proof replaces the original proof (text span of the first to the last
   tactic, from the trace's `pos`/`endPos`) in a fresh copy of the file, which is compiled with `lake env lean`.
   Only compiled proofs count. A proof that uses `sorry`, `admit` or a new axiom is rejected.
5. **Baselines on the same test theorems:**
   - each automation tactic alone, and a portfolio of them;
   - a parameter-matched model trained on the +automation track;
   - search with an untrained prior.

## Update 15 Dec 13:50: premise-selection data and retrievers

- **Premise corpus.** `scripts/export_premises.lean` exports every non-internal Mathlib constant with its
  pretty-printed type: 364,838 in all (278,318 theorems, 77,291 definitions, ctor/induct), in 11 minutes.
- **Labels.** `scripts/premise_labels.py` resolves identifiers in the tactic text to exported names: exact
  name, otherwise a unique suffix match. Tactic names, local-context names, binder names and hypothesis-like
  names are filtered out. 49% of train records name at least one theorem (1.08 labels per record), and 53% of
  atomic records do. Spot-checked; the remaining noise is small.
- **Retrieval, dev, 3,000 labelled records (seed 0), over all 278k theorems:**

  | retriever | R@1 | R@10 | R@64 | any@10 | any@64 |
  |---|---|---|---|---|---|
  | BM25 (name + type sub-tokens) | 2.8 | 17.1 | 29.0 | 24.4 | 39.1 |
  | dense `ret_v0`, 4.8M, 20k steps, bs 512 (final) | 3.2 | 19.2 | 38.8 | 27.2 | 50.8 |
  | (`ret_v0` at 10k steps, for reference only, not selected) | 3.7 | 21.0 | 39.9 | 29.2 | 52.3 |

  The dense retriever beats BM25, clearly at R@64. Its absolute recall is modest: there is no pretraining, the
  vocabulary is sub-tokens, and it is small. The final checkpoint, not the 10k one, is used, as the v1 protocol
  specifies.
