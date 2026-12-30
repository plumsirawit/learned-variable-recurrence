# What should v0.6 add for competition mathematics?

30 December 2026 · For Plum, the Director and the data team

**Add competition proofs, especially proofs that require choosing an
intermediate claim, witness, invariant or case split. Preserve the steps
that made the choice possible.** The biggest problem I found in v0.5
is that the volume of observations before the main theorem can hide
the supervision we actually want.

## Scope of the review

I downloaded the complete [v0.5 package](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.5/tree/cc2908630911aac10ec1be246792602032f315da)
(11,495,609,386 bytes including repository attributes and the checksum
inventory). All 609 listed files matched SHA-256. All four view counts
matched their Parquet footers. The raw, pair and grouped views overlap.
I also retrieved exactly the 37,576 referenced statement files and
39,603 retained proof files from the [pinned upstream export](https://github.com/prove2me/formalpedia/tree/919d330fa98a790175cff0dde487f3b2602b875f).
All 77,179 matched the hashes in the selection or metadata.

I scanned the source files programmatically and inspected selected
formal arguments to interpret the counts. This was a static analysis.
I did not individually adjudicate every mathematical argument or rerun
Lean on the export. All 157,545,024 Formalpedia events were accounted
for by file and ordinal, including 71,058,539 original pair events.
I applied all 48 membership maps and inspected the approved supervised
selection. I separately checked 1,045,031 historical Mathlib train
identities against the new package. Protected evaluation content stayed
out of the analysis. No new training followed.

## 1. The training unit should be a decision in a proof

The five largest filename patterns from the [initial review](V06_DATA.md)
are generated numerical chunks involving descent, factorials and prime
intervals. They provide **61,081,127 of 67,146,729 selected occurrences
(90.97%)**. These exercises can be valuable. Counting each certificate
step equally can obscure other skills.

For 39,198 of 39,603 files I found a unique line starting with the Lean
declaration `theorem solution`. Classify an event by its start line,
ending the solution region at the next detected unindented theorem,
lemma, definition or example. This is a location estimate. It cannot
establish whether an earlier lemma is necessary, repeated or irrelevant.
A production view should use elaborated declaration and dependency links.

| Selected occurrence location | Count | Share |
| --- | ---: | ---: |
| Before the solution marker | 65,628,974 | 97.74% |
| In the estimated solution region | 1,414,443 | 2.11% |
| After the next command | 30,155 | 0.04% |
| Unassigned | 73,157 | 0.11% |

One sampled numerical chunk used thousands of lines to establish
arithmetic prerequisites before its final short argument. In contrast,
some competition proofs introduced a stronger induction hypothesis,
derived positivity before clearing fractions, or factored an expression
before constructing a divisibility witness. Those choices are useful
training targets even when routine automation finishes each subgoal.

**Keep helpers.** Link them to the targets that use them. Give repeated
local certificates a separate sampling budget. Otherwise the original
problem can disappear in its own preprocessing. Track direct steps,
reachable prerequisites, unrelated auxiliary work and synthetic or
failed branches separately.

## 2. Corpus rows and executable actions have different denominators

Of the 67,146,729 selected occurrences, **10,455,441 are the bare token
`by`**. A further 31,114,732 carry the enclosing by-expression or
tactic-sequence syntax kinds. A sequence can contain a useful action.
In one class of examples, the same short command appears at multiple
nesting depths. A composite tactic can also contain alternatives whose
presence in the source says nothing about which branch succeeded.

With nonempty goals and tactics and the historical 192-character action
limit, 64,867,256 occurrences remain. Under the 1,200-character goal
projection they give 16,534,257 distinct goal–action pairs. Replacing
ASCII digit runs with a fixed marker leaves 2,561,556 patterns. Ten
patterns cover 58.43% of occurrences. Twenty literal tactics cover
76.40% of rows but 29.35% of supervised character positions including
EOS. These figures supersede the three-shard estimates for this
projection. Masking is a repetition diagnostic only.

For a sensitivity check, set aside the bare token, the four wrapper
kinds, null and identifier nodes, number and string markers, bullet
nodes and quoted punctuation kinds. This leaves **17,824,692 candidate
actions**. Of those, 455,390 lie in estimated solution regions. The
filter is deliberately crude. It can discard useful composites and
retain unusable fragments. Verify actions and full paths before training.

| Group | Selected rows | Short candidate actions | In estimated solution region |
| --- | ---: | ---: | ---: |
| Five largest numeric patterns | 61,081,127 | 15,755,663 | 67,986 |
| Workbook-like filenames | 222,585 | 68,669 | 67,894 |
| Remaining files | 5,843,017 | 2,000,360 | 319,510 |

The two leading groups differ by about 274-fold in selected rows yet
supply nearly equal numbers of short candidates in the solution region.
This is why I would measure v0.6 by verified decisions in distinct
problems as well as by total tokens.

## 3. What the competition subset teaches

The filename proxy containing `Workbook` covers 2,529 proof files,
one more than the publisher's provenance group. I used header links to
associate 2,515 proof files with 2,174 statement records and omitted
14 unresolved links from the following lexical analysis. For each
statement I examined the shortest linked solution body by characters.
Counts overlap and indicate syntax, not a semantic classification.
The choice of shortest body can favor automation.

- 1,668 statements mention real numbers and a comparison. Only 93
  have one of the selected finite-set, sum, product or counting markers,
  36 mention the selected divisibility or modular markers, and one has
  a selected geometry marker. Geometry can be encoded as algebra.
- 1,614 solutions use an intermediate assertion, calculation, extraction
  or sufficiency step. Of these, 1,612 also contain algebraic or arithmetic
  automation. The median count of those intermediate markers is six.
  A useful task is learning **what must be shown next** before calling
  the simplifier or arithmetic solver.
- 321 statements have several linked solutions. In 279 cases the
  solutions differ in at least one coarse tactic-class indicator.
  These are candidates for independent verification and alternative
  demonstrations. Different keywords alone cannot prove strategy diversity.
- Inspecting examples showed why support for a second proof matters.
  A recurrence bound may require proving a joint invariant for adjacent
  terms. A digit-existence argument may require proving nonemptiness,
  extracting an element and finally bounding it. Each can generate
  shorter exercises by moving the starting point along a verified path.

## 4. Keep the state that makes a tactic meaningful

In the Workbook-like subset, only 16 of 2,525 first retained states per
file exceeded 1,200 characters. Over all 199,409 retained occurrences,
122,468 exceeded the limit. In 23,024 cases the suffix contained no
goal marker at all. The suffix may still contain part of the target.
Even after the syntax filter and restriction to the solution region,
40,753 of 67,894 candidate actions have a clipped state (60.0%).
The problem persists at 2,400 characters for 23,371 candidates.

Record full ordered goals, local declarations, before and after states,
available premises and proof dependencies. Compare the current suffix
with a representation that preserves the target, binder types and a
bounded local context. Select context using information available at
the decision point. Future proof text cannot guide the model's inputs.
Measure truncation, reference visibility, collisions and verified search
on intermediate states as well as theorem starts.

An additional lexical check looked for names declared on ordinary
context lines and also used in the action. Of 46,390 rows with such
a name, 23,373 lost at least one of these names entirely under suffix
cropping. That count fell to 13,375 at 2,400 characters and 4,926 at
4,096. This proxy can confuse scopes and identifiers. Use elaborated
bindings to measure the actual loss before choosing a context budget.

## 5. A concrete v0.6 pilot for the Director

Start with a **1,000-problem audit batch** from approved, independently
screened sources. These are suggested design targets, conditional on
supply. Count parent problems before variants and chunks.

| Problems | Priority | Decisions worth preserving |
| ---: | --- | --- |
| 250 | Elementary number theory | Choose a modulus, factorization, valuation or divisibility witness |
| 250 | Combinatorics | Construct a map, count two ways, define a finite set, identify an invariant |
| 200 | Sequences and functional equations | Strengthen the induction claim, substitute strategically, prove injectivity or a bound |
| 150 | Geometry | Test a small supported synthetic or coordinate representation, retain translations and nondegeneracy assumptions |
| 150 | Algebra and inequalities | Prefer different intermediate bounds and factorizations over additional numerical substitutions |

- **Minimum useful lineage.** One stable parent problem ID shared by its
  proofs, edits and chunks, plus a generator or source-exercise ID where
  known. Start there even if a global family taxonomy is unavailable.
  Keep source notices, permitted roles and exact environment pins.
- **Two kinds of holdout.** Freeze 20% of families for transfer before
  generating variants. Within represented training families reserve
  some new instances to measure interpolation. Independently screen
  statements, aliases, auxiliary lemmas and translations. Never mine a
  protected benchmark for practice targets.
- **Buy alternative proofs selectively.** On a quarter of the training
  problems, seek a second independently verified approach. Check which
  state is shared and where the proofs diverge. Prefer a different
  witness or lemma over a change of syntax. Save successful action spans
  and separate failed branch events.
- **Build a curriculum from verified trajectories.** Start at a terminal
  subgoal, then remove one or two supplied steps, then ask for a whole
  proof without hints. Include sibling exercises requiring a changed
  witness, invariant or argument. Keep teacher-provided and model-generated
  actions distinct. Require independent verification of reconstructed
  full proofs. Report the cost of generating hints.
- **Compare before scaling.** At matched training FLOPs and teacher calls,
  compare uniform rows, family-balanced replay, the same synthetic data
  shuffled and ordered practice. Use paired unassisted solves, counts of
  new multistep solutions and lost solves on unseen families. Report by
  subject and source, then check transfer to miniF2F Valid on locked
  variants. Keep Test for confirmation. Do not convert hint-assisted
  completion into a claim about independent transfer.

This is a recommendation for the next data pin. No use of the v0.5
statement-only selection for EI follows from it. The pending auxiliary
screen and any exclusions must be resolved before confirmatory evaluation.
