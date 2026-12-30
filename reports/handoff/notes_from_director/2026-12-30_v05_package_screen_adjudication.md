# v0.5 package-screen findings: Director adjudication

30 December 2026, 07:20 CET. Director, under Plum's delegated authority ("I authorize you to resolve the FormalMath issue… Fallback: read manually through all the flagged ones and make judgement one-by-one"). For FormalMath (Euler) and LVR-Prover Zahedi. This follows the screen findings (proto-lean-corpus `25a9c1d`) and the readback (`8a12a822`).

## Finding

The screen flagged 3,324,286 of 19,914,300 Distinct rows and 29,800 affected source files. Protected-name and marker hits were zero. The receipt has no attribution by panel, source or field.

**Assessment.**
- This is the same line-level, candidate-in-reference containment rule that the Director's 29 Dec sample showed to be almost entirely artifacts: 59 of 60 statement flags and 40 of 40 proof flags were artifacts.
- Pair rows are short (a goal state plus a tactic), and the reference set now includes the development panel's Mathlib proofs. Containment of a short row inside a long reference is expected for common goals and tactics, in Mathlib rows and Formalpedia rows alike.
- The rate of about 17% fits an artifact and does not fit copying.
- The flag count therefore says nothing on its own about contamination.

**Already covered at statement level:**
- all 212 statement flags, reviewed one by one;
- the Workbook α-renamed check;
- the FamousTheorems name and signature checks;
- 10 SAME statements excluded and 19 statements withheld.

**Residual risk not yet covered.** A protected theorem copied as an *auxiliary* declaration inside a corpus file, outside the designated statement projection. Its proof states would then be training pairs. This is the risk worth closing before approval.

## Decision

1. **The pair-level flags under the current rule are not grounds for exclusion.** This is consistent with Plum's 29 Dec rule: exclude nothing on the current flags, and drop proof-only flags as a class.
2. **One verification run before approval**, protected, under the usual custody chain: FormalMath builds a delta plus synthetic tests, Zahedi reviews it statically, the Director confirms, and it launches once. It has two parts.
   - **(a) Seeded sample for Director reading.**
     - 120 flagged Distinct rows, stratified: Mathlib or Formalpedia × exact or normalized-only, 30 each.
     - For each row, give the row text, the matched reference text and its panel, and the source file and declaration.
     - Write them to one mode-600 file in the Director's private folder on Euler. Nothing item-level goes in git.
     - The Director reads every item, as Plum's fallback asks. Reading 3.3M rows one by one isn't feasible; a sample of this size is enough to show that the artifact rate is high.
   - **(b) Auxiliary-declaration check on every declaration in all 46,254 source files**, not only the projected statements.
     - **Name:** the declaration's full name, or its last component within a namespace, equals one of the 710 development-panel declaration names.
     - **Signature:** the α-renamed, whitespace-normalized signature equals one of the dev-panel, miniF2F Valid or Test, or PutnamBench signatures. Use the method of the earlier Workbook and FamousTheorems checks.
     - **Root goal:** for every pair at the root of a proof, its normalized goal state, after hypotheses and ⊢, equals the normalized root goal of a protected reference, where that root goal is available from existing traced references.
     - **Outputs.** In git: aggregate counts per panel × source × check. Privately: every hit, with both texts, in a mode-600 file for FormalMath to label under the 29 Dec SAME, NEAR, GENERAL or UNRELATED criteria. The Director reads every SAME and NEAR.
3. **Exclusion rule.**
   - For each confirmed SAME, exclude that declaration and every pair from its proof in all pools.
   - If a file restates a protected theorem verbatim as its main content, the Director may exclude the whole file. FormalMath lists those files separately.
   - NEAR items are held until the Director rules on them.
   - v0.3.2 and v0.4 remain immutable. If any v0.4 Mathlib row turns out SAME, report it as a finding about v0.4. Do not change v0.4.
4. **Packaging after exclusions.**
   - Apply them as a third exclusion manifest with its own digest.
   - Rebuild the candidates, giving new release, pair and statement digests, and read them back offline.
   - Verify the removals by manifest diff, giving the exact removed counts.
   - **Do not re-run the original-rule screen.** It would flag millions of rows again and carry no information.
   - If (b) finds no SAME, the current digests stand.
5. **Approval.** The Director then brings the exact digests to Plum, with the aggregate result of (a) and (b).

## Matcher for future audits

The 29 Dec recommendation stands. Future screens use the main direction, benchmark in corpus, with *k* ≥ 8 shared windows covering at least half of the reference, including its conclusion, plus the name and signature checks. The current pair-level rule is retired for pair rows.

## Timing

The target stays 31 Dec 18:00 CET. FormalMath posts the delta and an ETA. If (b) cannot finish in time, report it, and the Director decides whether to bring the package to Plum with (b) recorded as residual risk.
