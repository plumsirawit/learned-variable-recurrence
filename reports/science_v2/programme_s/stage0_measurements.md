# Programme S stage 0: lemma and supertactic signal in human Mathlib proofs (report)

**Basis:** frozen `prereg.md` §1 (1285b74).
- **Data:** LVR-FormalMath v0.4 at `462fc86c`, checksums verified; **train-split files only**. Dev and test rows were dropped on load.
- **Scripts:** `scripts/ps0_measure.py` (parse and measures) and `scripts/ps0_lean_check.py` (the 500-sample Lean check).
- **Records:** per-item records stay in `/tmp/lvr-spongn/programme_s/stage0/`. Only aggregates appear here.
- **Status:** CPU only; development data. No benchmark material was touched.

## Verdict on the preregistered decision rules (§1.5)

| rule | measured | threshold | result |
|---|---:|---:|---|
| human lemma signal thin: multi-step proofs with a cap-surviving stated step | **15.9%** (7,046 / 44,315); literal-prereg definition (D1 off): 14.7% (6,500) | < 10% | **not thin** |
| hindsight compensates: non-trivial, cap-fitting hindsight lemmas | **≈ 61,900** [58,100, 65,500] | ≥ 10 × 12,638 = 126,380 and ≥ 50,000 | **no**, ≈ 4.9× the human count (moot, since the human signal is not thin) |
| supertactics viable: 64-macro *text* library shortens multi-step proofs (odd half) | **5.2%** | ≥ 10% | **not viable** as exact macros |

**Reading:**
- Human Mathlib proofs carry a usable stated-lemma signal: about 12.6k cap-surviving `have`/`suffices`/`obtain`/`calc` statements in about 7k proofs.
- Hindsight cuts add about 5× more non-trivial, cap-fitting candidate statements.
- Exact recurring tactic sequences are rare, so "supertactics" mined as literal macros would touch about 5% of proofs and save about one step each.
- Only *templates* recur (head sequences such as `refine; ·; ·` or `rw; exact`). A template fixes the shape, but its arguments still have to be generated.
- **For stage 3:** the lemma action has data behind it; the supertactic action, as literal macros, does not.

## 1. Proof shape (train split)

- **Coverage:** 5,300 train files contain at least one outermost `by` block. Of those blocks, **78,844 proof units** (theorems, instances and defs alike).
- **Excluded:** 730 sequence steps outside any `by` block.
- **Proof length** (top-level steps):
  - 1 step: 34,529 (43.8%); 2: 18,815; 3: 10,965; 4: 5,652; 5: 3,188; 6–10: 4,663; > 10: 1,032;
  - **median 2, p90 5**, as in the earlier micro-strategy block;
  - **multi-step proofs (≥ 2): 44,315 (56.2%)**.
- **Nesting depth** (max sequence level; nested `by` and `·` blocks count):
  - 1: 61,199 (77.6%); 2: 13,050 (16.6%); 3: 3,572 (4.5%); ≥ 4: 1,023 (1.3%).
- **Steps:** 291,554 at all levels, of which 191,777 are top-level.

## 2. Human stated propositions (§1.1)

| class | steps |
|---|---:|
| `have`/`haveI`/`replace` with a type | 13,057 |
| `suffices h : T` | 357 |
| `suffices T by/from` (anonymous; deviation D1) | 1,310 |
| `obtain`/`rcases` … `: T` | 945 |
| `calc` | 731 |
| `show T` | 14 |
| **total stated** | **16,414** (5.6% of all steps) |
| unstated (`obtain … := e` 9,506; `rcases` 3,692; `have … := e` 5,147; `replace` 352; `haveI` 50) | 18,747 |

- **Proofs with at least one stated step:** 8,780 (11.1% of all units). Multi-step proofs with one: 8,172 (18.4%).
- **Statement length T:** median 28, p90 72, p99 163 characters. All 16,414 fit the 1,200-character goal window.
- **The 192-character cap** (the Programme C training filter):

  | class | stated steps | share |
  |---|---:|---:|
  | (a) the whole step exceeds 192, so it is dropped from training | 3,776 | 23.0% |
  | (b) … of which `have h : T` alone would fit | 3,676 | 97% of (a) |
  | (c) T alone exceeds 192 | 77 | 0.5% |
  | survives the cap | 12,638 | 77.0% |

  **The cap removes almost a quarter of human lemma statements, and nearly all of those because their inline proof is long, not their statement.** Splitting "state T" from "prove T" into separate actions, which is the H-S action design, would recover about 3.7k statements.
- Step length overall: median 109, p90 312, p99 863 characters.

## 3. Supertactics and macro libraries (§1.2)

- **Text n-grams** (whitespace-normalized, bound names placeholdered) recurring in ≥ 20 distinct proofs touch **4.9%** of multi-step proofs.
  - **Top 2-grams:** `ext; simp` (1,266 proofs, 480 files), `ext; rfl` (231), `dsimp; infer_instance` (100), `intros; ext` (91), `cases f; cases g` (67).
  - **Top 3-gram:** `cases f; cases g; congr` (46).
  - Longer n-grams are mostly file-local (for example 10 proofs in 1 file).
- **Head templates** recurring in ≥ 20 proofs touch **96.0%**.
  - **Top 2-grams:** `·; ·` (7,849), `rw; exact` (5,370), `ext; simp` (3,542), `have; have` (2,132), `refine; ·` (2,075).
  - **Top 3-grams:** `refine; ·; ·` (1,928), `constructor; ·; ·` (1,341), `by_cases; ·; ·` (947).
- **Greedy libraries:** selected on the even file-hash half, evaluated on the odd half (22,591 multi-step proofs).

  | library | M = 16 | M = 64 | M = 256 |
  |---|---:|---:|---:|
  | text macros: proofs shortened | 4.7% | **5.2%** | 5.6% |
  | text macros: steps saved per shortened proof (mean) | 1.02 | 1.04 | 1.05 |
  | head templates: proofs shortened | 59.3% | 80.3% | 92.4% |
  | head templates: steps saved per shortened proof (mean) | 1.20 | 1.35 | 1.49 |

## 4. Hindsight lemmas (§1.3, amendment 1f5600a)

- **Candidates:** 112,932 (the first goal before top-level step i ≥ 2 in multi-step proofs), 2.55 per multi-step proof. That is about 6.9× the 16,414 human stated steps.

  | property | count | share |
  |---|---:|---:|
  | distinct from the parent goal (normalized target) | 89,785 | 79.5% |
  | `have h : <target>` fits within 192 | 103,011 | 91.2% |
  | rendered goal list fits the 1,200 window | 109,211 | 96.7% |
  | the cut leaves side goals (> 1 goal) | 12,600 | 11.2% |
  | distinct and cap-fitting | 80,214 | 71.0% |

- **Target length:** median 49, p90 169, p99 613 characters.
- **Duplicates:** 80,718 distinct normalized targets. 9,385 candidates (8.3%) share their target with another proof.
- **Lean check, 500 sampled from the 89,785 distinct candidates** (seed 20261230):
  - **Reached:** 474. Unreachable: 26 (21 position mismatches between the recorded span and the source, 3 with no sorry state, 2 prefix failures).
  - **State agreement:** the reached goal agrees with the recorded goal (200-character prefix after normalization) in 446 of 474 (94%).
  - **Closed by at least one single automation tactic** (10 s each): **106 / 474 = 22.4%** [Wilson 95%: 18.8, 26.3].
    - By tactic: `aesop` 101, `simp` 48, `norm_num` 26, `rfl` 24, `omega` 4, `linarith` 0, `decide` 0.
  - **Non-trivial and cap-fitting:** 327 / 474 = **69.0%** [64.7, 73.0]. Extrapolated to the distinct population: **≈ 61,900 [58,100, 65,500]**.
- **Against the human signal:** about 61.9k non-trivial, cap-fitting hindsight statements against 12.6k cap-surviving human statements, i.e. **≈ 4.9×**.
  - Hindsight statements are longer (median target 49 against 28 for human T).
  - They are chosen by position, not by a mathematician, so many will be "the goal after a rewrite" rather than a reusable lemma.

## 5. Stage-3 sketch: three sources for T (proposal text only; stage 3 needs Plum)

1. **Human stated steps** (≈ 12.6k after the cap, ≈ 16.3k if statement and proof are split):
   - the highest-quality T, chosen by authors;
   - supervise "state T", then recurse on T and on the continuation.
2. **Hindsight cuts** (≈ 62k non-trivial):
   - weighted lower;
   - filtered to cuts that **shorten** the remaining proof: the continuation after `have h : T` is shorter than the original suffix, or T recurs across proofs (the 8.3% duplicates are the natural "lemma-like" subset);
   - cuts closed by single automation become *tactic* supervision, not lemma supervision.
3. **Search-derived utility** (later):
   - T proposed during AND/OR search (stage 1) whose proof was reused, cached or shortened a verified proof;
   - weighted by that utility;
   - teacher scaffolds (item D) as a fourth, external source.

**Mixing proposal:** start at human : hindsight = 1 : 1 by example count with hindsight down-sampled, and ablate {human only, human + hindsight, + utility} at matched updates.

## Deviations (recorded before any affected outcome was used for a decision)

- **D1, anonymous `suffices`.** The prereg's literal rule counted `suffices T by …` as unstated, but in Lean 4 that form states the type T. It was found on a 25-step parser check before the full run. The table counts these 1,310 steps as stated; the literal-prereg values are given where they matter (rule 1).
- **D2, repeated elaborations.** Lean records some source spans more than once: the same `by` block re-elaborated later in file order. The first full pass nested these copies under the first one; the script's built-in order-violation counter flagged 1,188 cases.
  - Fix: keep the first event per (kind, span) in each file; 15,346 duplicate events were dropped, and order violations went to 0.
  - The first-pass numbers differ only slightly (78,905 units, 44,356 multi-step, 7,046 cap-surviving proofs, the same stated counts within 0.1%), mostly in the depth tail.
  - The Lean-check sample was drawn after the fix.
- **D3, how the Lean state is reached.** The prereg said "replay the human proof's first i − 1 top-level steps". This is implemented by elaborating the file prefix up to the declaration, then the declaration with steps i … end of its sequence replaced by `sorry`. The human steps 1 … i − 1 are therefore elaborated in place, which is equivalent. The tactics run as `focus; tac; done`, so they must close the first goal only.
- **D4, operational.** The first Lean-check run (8 workers, one REPL each) leaked memory: each file prefix re-imports Mathlib into a retained environment. It triggered a machine-wide OOM at 22:40 that killed this session's processes. The rerun used a fresh REPL per sample under a 96 GB memory cap and resumed from the 272 finished samples. The sample and the per-item procedure are unchanged.

**Compute:**
- the parse: 3 passes (pass 1, the D2-corrected pass, the literal-D1 pass) of about 1.5 CPU-min each;
- the Lean check: 4,393 s of per-sample wall time over 500 samples, plus the aborted first run's ≈ 1.3 core-h;
- **total ≈ 3.5 CPU core-h**, against a stage-0 cap of 30 (target 12).

**Optional Zahedi aggregate (§1.4):** not requested yet. It waits until both Programme C waves are reconciled.
