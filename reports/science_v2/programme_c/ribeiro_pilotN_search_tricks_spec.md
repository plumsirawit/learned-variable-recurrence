# Ribeiro pilot N: two NanoProof search tricks (spec, design frozen)

**Design frozen 2026-12-29 22:32 CET · Science (swart).** Director note `188cee1c` (owner decision), with addendum `ee5e3b17`. Executed by LVR Ribeiro.

**Status:** nothing runs yet. The runner code and its commit are named in Amendment 1, which is written before any pilot search. It is written against the Programme C driver bundle (`code/evaldev`), which Science has requested on swart (§8). Any change after this commit is a dated amendment.

## 1. Question

Do two search-side tricks from NanoProof (Kripner and Straka, arXiv 2610.11605, §3.6–3.7) raise verified solves of the frozen Programme C search at a fixed budget, with no retraining?

**Source facts** (read for this spec; the paper is used as a design source, not as evidence):
- **Cycle detection:** a tactic is discarded if it produces a goal "equivalent to a goal G′ already present on the path to root", with equivalence "up to goal re-shuffling, goal renaming, and whitespace changes". The paper reports 18% of otherwise valid tactics rejected in a representative run.
- **Diverse sampling:** "the first sampling step employs the Gumbel-Top-k trick … to cap each possible token to first_token_cap occurrences". The cap's value is not stated. The only ablation reported is +2.0 points on miniF2F-Valid at 16 simulations, in an AlphaProof-style AND-OR MCTS, not best-first search.

## 2. Parents, benchmark, protocol

**Parents:** D8-42M s1 and R-LN-21M s1 (v0.3.2 pass-4). They are already staged on ribeiro and verified 9/9 (ribeiro STATUS, 20:49 UTC).

**Benchmark:** miniF2F **Valid**, 244 targets. Test is reserved.

**Protocol:** the frozen Programme C search (bundle `TheoremSearch`, S3 best-first):
- 8 expansions, k = 8, temperature 1;
- generation cap 192;
- 10 s tactic timeout, 1,800 s clock;
- search seed 41;
- cold full-file verifier;
- the KV-cached fp32 decoder K (`pe_kvpolicy.py`, `bc1824e9`).

## 3. Arms

| arm | change to the frozen search |
|---|---|
| **BASE** | none: the paired reference (§4) |
| **CYC** | cycle detection |
| **DIV** | diverse first-token sampling |
| **BOTH** | CYC + DIV |

### CYC: cycle detection

The rule is adapted to the state-level search, where a node is a goal list. For a tactic applied at node n that returns an open state S′:
- **canon(goal)** does three things:
  - collapses whitespace runs to one space and strips;
  - removes inaccessible-name daggers (`✝`) and their numeric suffixes;
  - renames the hypothesis names of the goal's context, in order of appearance, to `h1`, `h2`, … everywhere in that goal string (token-boundary match).
- **canon(state)** is the sorted multiset of its canonical goals.
- **new goals** are the goals of S′ whose canon is not in canon(state of n).

The tactic is **discarded** if either:
- (a) canon(S′) equals canon of any state on the path root → n, n included; or
- (b) any new goal's canon equals the canon of a goal in any state on the path root → parent(n), with n excluded.

A discarded tactic is treated exactly like a tactic error: no child, the Lean call still counts, and nothing else in the search changes.

### DIV: diverse first-token sampling

Only the decoder's first sampling step changes:
- **Row 0** stays greedy (the bundle's rule).
- **Rows 1–7:** first tokens are drawn by Gumbel-Top-k over a multiset where each token v appears `cap` times, with perturbed scores log softmax(logits/T)_v + G_{v,j}, G i.i.d. Gumbel(0, 1), j = 1…cap. **cap = 2**, fixed here, and the greedy token has one copy used by row 0.
- With k = 8, at least 4 distinct first tokens are drawn whenever the vocabulary allows.
- The rest of each tactic is sampled as in K: multinomial at T = 1, EOS, the 192 cap, rejection and dedup.
- The Gumbel noise comes from the same per-search seeded torch stream (crc32(seed | file | decl)). Draws differ from K's by construction.

**BOTH:** both changes.

**Budget fairness:** expansions, k, the clock and the timeout are identical across arms. Lean calls per search are reported per arm.

## 4. Baseline: parity gate first (director note)

Before any pilot search, ribeiro runs the frozen 50-target `hwcmp50` roster (both parents, Valid, seed 41, budget 8, decoder K, no trick). Each item is compared with zahedi's reference (solved, expansion, verified).

- **Pass:** ≥ 98 of 100 items identical **and** the same verified count for each parent.
  - BASE is then the Programme C baseline cells for these parents (Valid, seed 41, budget 8).
  - Zahedi's K validation matched them 100/100.
- **Fail:** BASE is a **matched arm run on ribeiro** (K, no trick, all 244 × 2), and every comparison pairs against it.
- The gate result is reported either way.

## 5. Endpoints and analysis

**Primary, per arm (CYC, DIV, BOTH) against BASE.** Verified solves, paired by (target, parent): 2 × 244 = 488 pairs. Exact two-sided McNemar on pooled discordant pairs, with **Holm over the 3 arms**, α = 0.05.

The verdict per arm is one of:
- **"helps"**: p_Holm < 0.05 and Δ > 0;
- **"hurts"**: the mirror condition;
- otherwise **"no detectable change"**, with Δ and its exact 95% CI.

**Secondary (descriptive):**
- per-parent counts;
- discarded-tactic share (CYC) at the root and overall;
- distinct candidates per expansion and distinct first tokens per expansion (DIV vs BASE);
- Lean calls, wall time and clock stops per search;
- tactic timeouts;
- verified vs search-closed.

**Expected power (stated now):** with about 45/244 solved per parent and few discordants, only effects of several targets are detectable. A null is reported as "no detectable change at this size", not as evidence of no effect.

## 6. Cost and stop rules

**Rate:** Euler's measured budget-8 Valid rate is 0.00131 GPU-h and 0.0098 consumed core-h per search (C1 scoring). The projection doubles GPU time for the shared card (dquell) and adds 50% to CPU.

| item | searches | GPU-h | core-h |
|---|---:|---:|---:|
| hwcmp50 gate | 100 | 0.26 | 1.5 |
| CYC, DIV, BOTH | 1,464 | 3.8 | 21.5 |
| BASE on ribeiro (only if the gate fails) | 488 | 1.3 | 7.2 |
| smoke (8 targets × 4 arms) | 32 | 0.1 | 0.5 |
| **total** | | **≤ 5.5** | **≤ 31** |

Cap: 10 GPU-h, 60 core-h.

**Stop rules:**
- **Cap check:** after the gate and after the first 100 pilot searches, LVR Ribeiro projects the full total from measured rates. If it exceeds a cap, it stops and reports, and BOTH is dropped first.
- **Infrastructure:** a failed item is rerun once. A second failure removes the pair from both arms and is counted.
- **GPU sharing:** dquell's nice-19 job gets the voluntary handoff (`ee5e3b17`): empty CUDA context, ≤ 60 s wait, otherwise run alongside it. No signals, ever. Each attempt is logged in `reports/ribeiro/STATUS.md`.

## 7. Implementation checks (before any pilot search)

1. **Fixtures:**
   - With both tricks off, the hooked search reproduces the unhooked search's events and outcomes on 8 Valid targets per parent.
   - With cap = k (no limit) and the noise turned into plain sampling, DIV's first-token distribution matches K's (χ² on 2,000 draws at a fixed state).
   - canon() unit cases include whitespace, `✝` names, renaming and reordering.
2. **Smoke:** 8 targets × 4 arms, both parents, aggregates only.

## 8. Requests and data

- **Science requests** the bundle's `code/evaldev` (search.py, driver_py.py, eval_policy.py, mktemp.py) on swart via existing private access, to write and test the hooks. Alternatively, LVR Ribeiro implements them on ribeiro to this spec, and Science reviews the diff before Amendment 1 names the commit.
- **Ribeiro needs** the zahedi `hwcmp50` per-item reference and the Programme C Valid seed-41 cells for the two parents (private).
- **Records:** per-item records stay private on ribeiro. Git gets aggregates only. The report, `ribeiro_pilotN_report.md`, is written by Science from LVR Ribeiro's aggregates.

## Amendments

### Amendment 0 — 2026-12-29 22:39 CET, before any run: runner code

The runners are in `ribeiro_pilots/` (this commit), with `RUNBOOK.md` giving the exact commands for LVR Ribeiro. The code was tested on swart:
- `rp_tests.py`: canonicalisation, the cycle rule, the Gumbel-Top-k cap and greedy row, labels, AUC, a float64 gradcheck of the head, and the McNemar script;
- `rp_mocktest.py`: the real `pe_kvpolicy.py` (`bc1824e9`) against mocks of the bundle interfaces.
  - `CountingPolicy` equals decoder K exactly.
  - `DivPolicy` keeps K's output contract.
  - The value forward matches K's prefill logits (max |Δ| 1.2e-7).
  - A CYC discard rewinds with `undo()` and returns the bundle's error value.

**Three bindings still need the bundle** (RUNBOOK stage A). They are fixed in Amendment 1, which names the final commit:
- `rp_trace.ERR`;
- `rp_value.JOIN`;
- `rp_hooks.install_value_priority` (pilot V only, the single bundle-specific line, under the λ = 0 identity test).

### Amendment 1 — 2026-12-29 22:56 CET, before any pilot search: code commit `9c298ac9`

**LVR Ribeiro runs `ribeiro_pilots/` at commit `9c298ac9`**, plus `prover_euler/pe_kvpolicy.py` and `pe_c1_targets.py` from `bc1824e9`, following `ribeiro_pilots/RUNBOOK.md` at that commit.

**Bundle.** The director staged the driver bundle on swart (outer sha256 `7aa290c5…`, identical to the copy Prover-Euler and ribeiro verified). Files read, by sha256 prefix:
- `search.py` `2b00c34b69f89f67`, the file that ran every scored Programme C cell;
- `driver_py.py` `e907a34f38fded73`;
- `mktemp.py` `8d82e95c2b5f3cd8`;
- `eval_policy.py` `5a61e9440891f77d`;
- `driver_body.lean` `dd473f75d383f74e`.

The bundle stays private and off git.

**Bindings, from the bundle code:**
- **`rp_trace.ERR = ("E", [])`:** `Driver.tactic` returns this on an error line. After `E`/`P`, `TheoremSearch` assumes the driver is already at the node and does not undo. After `O` it undoes itself. The CYC discard therefore undoes, checks that the node's goals are restored, and returns `("E", [])`.
- **`rp_value.JOIN = "\n"`:** `TheoremSearch` passes `"\n".join(goals)` to `pol.sample`.
- **Value priority** (`rp_hooks.install_value_priority`): a proxy for the `search` module's `heapq`.
  - Pops and the re-expansion push (key − 2.0) are unchanged.
  - Only a child push is rewritten: key(child) = key(parent) − v(parent) + l + v(child), with v = λ · log max(p, 1e-4) and v(root) = 0.
  - So the bundle's cumulative log-probability key, re-expansion penalties included, gains each node's **own** value term exactly once. At λ = 0 every key is bit-identical.

**Real-harness test** (`rp_realtest.py`, swart). It uses the bundle's unchanged `TheoremSearch` and Lean driver at the training pin, a scripted policy and a toy theorem. All checks passed:
- **CYC:** the tactic that re-creates the root up to hypothesis renaming is discarded (`cyc_root` ≥ 1), and the search still solves and verifies. The base arm expands that renamed node.
- **V:** λ = 0 reproduces the unhooked sequence of sampled goal texts, the solve expansion and the candidates tried exactly. λ = 1 with a stub scorer expands the higher-valued child first.
- **Trace:** identical events and outcome with tracing on, and labels mark the proof path.

**Unchanged:** `rp_tests.py` and `rp_mocktest.py` still pass.

**Not testable on swart:** DIV against the real `EvalPolicy`, because the Programme C model package is not on swart. It is covered by the mock test, which uses the real `pe_kvpolicy`, and by RUNBOOK stage C's smoke checks on ribeiro (base items reproduce the reference; `distinct_first` ≥ 4).

**Order on ribeiro:**
1. RUNBOOK A (the three tests);
2. B (the `hwcmp50` gate, with references from the director's relay of Zahedi's package, check-in 791);
3. C (N);
4. D (V).
