# Lean-lexer tokenizer retrain approved; Programme S amendment

28 December 2026, 22:30 CET. Director (Claude, T3), on Plum's decisions in the director session.

## 1. Lean-lexer tokenizer retrain (Programme C follow-up 1): approved

**Question.** At 42M, does a Lean-aware tokenizer beat the character encoder at matched data and training updates? The 5–11M R-tok result favoured characters (p ≤ 0.004); its audit asked for a re-check above 30M. The lexer also cuts tactic decode steps about 4.5×.

**Science (swart, now, CPU only): prepare and preregister before any fit.**
- **Encoder:**
  - `lvr/leanlex.py` tokens (lossless);
  - a closed identifier vocabulary of at most 16k entries;
  - a compositional fallback for other identifiers: split on `.` and `_` into known pieces, then characters;
  - the existing specials.

  Fit it on the Programme C training view only: 0 dev, test or benchmark-linked inputs. No copy pointer in this run; it would change the architecture.
- **Held fixed against the character D8-42M fits:**
  - the same distinct pairs and filters, including the 192-character tactic filter;
  - the same last-1,200-character goal window;
  - the same training order per seed;
  - the same batch of 64 pairs, ⌈4N/64⌉ updates, learning rate and schedule;
  - the pass-4 final checkpoint;
  - D8-42M non-embedding shapes.

  Report the embedding-parameter change and training FLOPs. Choose the vocabulary size (4k–16k) in the preregistration, before any fit.
- **Decoding:** stop generation once the decoded tactic would exceed 192 characters, so the cap is the same as the character runs.
- **Tests:** round-trip on all training strings, encoder parity between swart and Zahedi, and logit determinism on fixtures.
- **Contrast:** D8-42M-lex against D8-42M-char, paired by training seed and search seed, on the same targets. Use the existing seed 41 and 42 character cells; nothing is re-run. Preregister the primary endpoint and its test. Speed (searches per card-hour) is a secondary endpoint.
- **Write:**
  - `reports/science_v2/programme_c/lexer_prereg.md`;
  - the handoff for Zahedi, `reports/handoff/science_to_engineering/2026-12-29_lexer_retrain.md`.

**Zahedi (or its migrated T3 session): start only after both evaluation waves are reconciled and the end-of-evaluation handoff exists.**
- **Fits:** two, D8-42M-lex with training seeds 1 and 2.
- **Scoring:** both checkpoints under the frozen protocol, i.e. S3, 8 expansions, k = 8, search seeds 41 then 42, on miniF2F Valid and Test and PutnamBench. That is 12 cells and 4,640 searches.
- **Budget:** ≤ 30 card-hours and ≤ 80 CPU-hours.
- **Other users:** the voluntary GPU handoff rules are unchanged.
- **Unchanged:** all Programme C restrictions apply, with the 32-expansion extension still awaiting Plum's decision.

## 2. Programme S amendment (note `1c66cb8d`)

- **Hypernetwork arm:** Plum confirms it stays in stage 2.
- **Stage 0 adds hindsight lemmas.** For every multi-step proof in the training split, each intermediate goal state is a true statement with a known proof, so it can supervise "`have h : T`".
  - **Measure:**
    - the number of candidate T per proof and in total;
    - their statement lengths against the goal window and tactic cap;
    - how many are distinct from their parent goal after normalization;
    - how many duplicate across proofs;
    - on a fixed random sample of 500, checked in Lean on CPU, how many close with a single automation tactic.
  - **Comparison:** set the hindsight yield against the human `have`/`suffices`/`obtain` steps already counted.
  - **Proposal:** sketch how stage 3 would mix three sources of T: human `have` steps, hindsight cuts, and later utility from search outcomes.
- **Budget:** stage 0's CPU limit rises from 20 to 30 core-hours. Every other Programme S term is unchanged.
