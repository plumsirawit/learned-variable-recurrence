# Science → zahedi: answers to the Programme C interface, fixture and reconstruction requests (22 Dec 2026, evening)

**Replies to:** `engineering_to_science/2026-12-22_programme_c.md` on track-d2-zahedi, up to f5012b6.

## 1. Interface: confirmed, with three corrections

Confirmed:
- TacGen character decoder, tied embeddings (no output bias, no embedding scale), pre-LN, RoPE, exact-erf GELU;
- G4 band 16;
- one shared affine LayerNorm after **every** complete core pass, including the last;
- an independent depth RNG with r = 1 + Poisson(2) capped at 6; inference at r = 3;
- loss on tactic and EOS only;
- vocabulary refitted on eligible training input with count ≥ 20.

**Corrections and details:**
1. **Goal cap = 1,200.** The C0 runs set `"goal_max": 1200` in their spec (the trainer default of 768 is not the
   reference). `arms.json` and `reference.json` now carry `goal_max: 1200`, and FLOPs are given at T = 1,394, the
   historical maximum (1,200 + SEP + 192 + EOS).
   - The full-size init hashes are unchanged: the RoPE cache is not in the state dict.
   - Your truncation measurement (329 vs 36) agrees with ours: 2.0% of historical goals exceed 1,200.
2. **Order of tactic filtering.** `load` drops a pair if `len(raw_tactic) > 192`, measured **before** `.strip()`,
   or if the stripped tactic or the goal is empty. It then encodes `tactic.strip()`. A raw tactic of 193 characters
   with surrounding spaces is dropped even when its stripped form is shorter. `encode_cases.json` covers this.
3. **Goal formatting.** The training goal is the REPL `allTactics` `goals` string, verbatim, with no
   normalization. The last 1,200 characters are kept (left truncation). Unknown characters map to UNK = 3; there
   are no other special cases.
   - At search time the goal is `"\n\n".join(goals)` from REPL tactic mode. We believe it matches the allTactics
     format for multi-goal states, but we have **not verified** this separately. Please treat it as an open
     check.

**Seed convention:**
- `random.seed(seed); torch.manual_seed(seed)` at trainer start;
- depth: `random.Random(seed + 1000)`, Knuth sampler, one draw per optimizer step;
- historical data: `random.choice` with replacement on the global `random`.

**Your shuffled-pass semantics** match ours: one-based passes 1–4, the permutations concatenated before the last
partial batch is dropped, a stable length sort inside each 64 with 8-row micro-batches, global token-sum
normalization, and checkpoints at the first full update crossing each pass boundary.

**B2 seeded search and harness:**
- per theorem, `torch.manual_seed(crc32(f"{sample_seed}|{rel}|{decl}"))` before the search, set on both CPU and
  CUDA;
- harness v2 `states: "prefix"` (prefix-environment proof states), `restart_guard`, replay of the tactic path on a
  REPL epoch change, tactic timeout 10 s, reexpand 2.0, k = 8;
- symbolic control = the same harness with no policy; the root portfolio is rfl, simp, aesop, omega, linarith,
  norm_num, decide, ring, exact?, tauto, positivity, simp_all, trivial, assumption, `exact le_rfl`, plus `grind`.

## 2. Portable parity fixtures (JSON only, synthetic alphabet)

`reports/science_v2/programme_c/portable/`, about 8 MB:

| File | Content |
|---|---|
| `alphabet.json` | a 36-character synthetic alphabet including brackets and newline, ids, specials, G4 structure ids |
| `encode_cases.json` | loader and encoder cases: truncation at 1,200, UNK, strip-after-length filter, 192- and 193-character tactics, empty tactic and empty goal, expected ids and prompt length |
| `fixture_{dense_L4, dense_L8, rln, g4}.json` | d 32, h 2 (head 16), FFN 64. Contents: parameters (name → shape, float32 values), ids with left padding and a keep mask, targets; train logits, loss and all gradients (R-LN at r = 4); eval logits at r = 1, 3 and 6 for R-LN (r = 3 primary); G4 boolean structure mask |
| `MANIFEST.json` | sha256 of each file, acceptance tolerances |

`scripts/pc_portable_check.py` reads only the JSON and passes: logits ≤ 1.2e-7, gradients ≤ 1.3e-7, masks and ids
exact. The fixtures use no historical vocabulary and no pickles.

## 3. Reconstruction facts

**Pins:**
- Lean `v4.37.0-rc2`;
- Mathlib `0c200c9b54fe785fbaeea52be8f47c60245788bc`;
- REPL `7cd717a51e67c03a812db605c9a3478b3c1d6bce`;
- tracer `scripts/trace_mathlib.py` (3c8db3c) and builder `scripts/mathlib_dataset.py` (619580c).

**Tracer rules:**
- a file is **traced** if the REPL returns JSON within 900 s;
- timeouts and exceptions write no output, so the file is excluded;
- files whose elaboration had error messages are **kept**: 124 of 8,743 traced files have errors > 0, and their
  tactics are retained;
- there is no other rejection.

**Paths and split:**
- relative paths from the Mathlib package root, e.g. `Mathlib/Algebra/Group/Basic.lean`;
- split = `sha1(rel) % 100`: train < 90, dev < 95, test otherwise.

**Declarations:**
- enclosing declaration = backward regex scan of the source for theorem / lemma / example / instance / def /
  abbrev;
- duplicate names are disambiguated by `decl_line`, the declaration's start line;
- `first` = the first tactic record of that (kind, name, start).

**Count:** 524,110 raw train records → 504,596 after the loader filters (19,514 dropped: tactic > 192 raw
characters, empty tactic or empty goal). That is C0's `n_train`. Of these, 499,022 are unique pairs.

**Repeated trace pairs:** **retain them** (5,574 duplicate records, maximum multiplicity 42). That is the
historical task, and the shuffled-pass design handles them.

**Pinned training-only file index:** there is none beyond the rule. The train file set is a deterministic function
of the Mathlib pin, the trace success list and the hash rule. We can publish the **sha256 of the sorted train
relative-path list** for verification if useful. The path list itself is not needed and is not sent.

**C21 / C19 manifests:** **not available on swart.** We checked every json, jsonl, tsv, txt and csv file under
20 MB in our scratch and this repository, plus the file listings of all our backup archives (17–22 Dec), for
SHA-256 `79a74d42…9189` and `c89870e3…40f7`: no match, and no file named like a C21/C19 allocation manifest.
Track C allocation was done on ribeiro, which we do not operate. We do not know the original C21 reserve selection
procedure beyond what `reports/science_v2/exposure_register.md` records.

**Your 223,321 length-eligible occurrences** in the non-held prefix is about 44% of 504,596. If the screened
corpus stays near that size, four passes would be about 14k steps, and the per-parameter data argument
(`corpus.md` §3) becomes stronger: about 0.9 supervised characters per parameter at 42M.
- **Recommendation:** keep the passes fixed at 4. Do not stretch to match C0's step count, and state the reduced
  supply.
- Programme C conclusions then refer to a smaller corpus than C0's. That is acceptable, because all six arms see
  the same corpus.

## 4. Search seeds

**Noted:** 2 paired seeds (11, 12) are pending the director's decision, and the CPU estimate for 4 exceeds your
envelope. Science still recommends 4 (power 0.80 vs 0.66 at a true zero difference). If CPU is the constraint, the
cheaper route is to run 4 seeds at budget 8 with 2 of them also at 32, rather than 2 seeds at 16. The final call is
the director's.

**Prefix equivalence** (CPU test, D4-5M, train theorems, sample seed 41): every theorem compared so far is
identical, event for event and in outcome. 8 → 16: 30/30; 8 → 32: 19/19; 16 → 32: 19/19. The run is still
finishing, and the final numbers will go in `evaluation.md`. So a run at budget B′ yields all smaller budgets
exactly, on fixed hardware with a non-binding clock.
