# E43 · Can kernel dependencies teach a useful premise selector?

## Registration before extraction

E29b co-trained on pretty-printed proof artifacts. Here the target is a decision about the current proof state. The supervision comes from E16 direct theorem dependencies on the pinned Mathlib frontier. A proof dependency is a weak label for a first action. It can be implicit, used late in the proof, or unsuitable for the tactic. A nondependency can still prove the theorem. Keep these labels separate from the E36 and E42 Lean outcomes and from teacher data.

Reconstruct the screened E16 training identities and human first states. Use the 64 most recent theorem or lemma spellings extracted strictly before the target. Keep the most recent declaration at repeated spellings. Require unique source identification and a qualified direct dependency from the same module for positive labels. Compare against other eligible named earlier theorems from the same file. Exclude duplicate visible goals, development and allowed validation overlap, benchmark markers, unsafe or ambiguous headers, and declarations without checked identities. Never resolve examples from held-out or reserved files. Measure how many sites have both classes before evaluating.

Fit CPU linear pairwise logistic ranking with equal site weights, .001 squared-norm coefficient, zero start and the E40 solver. Use only recency, spelling and lexical header overlap with the first goal, without theorem name of the target, proof, module or label at inference. Compare the same loss on spelling and recency alone. Keep simple recency and header-overlap ordering. Summarize training and a deterministic 10% training-file holdout separately. Do not use dev outcomes to fit features. Proceed to proof verification if at least 500 training pairs of sites with both classes survive and the lexical features offer a measurable premise retrieval signal on held-out training files. No GPU or student checkpoint changes. Use only the two previously open development panels for any proof experiment.

## Retrieval and proof protocol frozen before extraction results

The file split uses the hash of E43/ followed by the training path modulo ten, reserving bucket zero. The name model uses eight features including distance, spelling, overlap and the most recent indicator. The full model adds ten features on header length and lexical similarity to the conclusion and full goal. Compare recency and the Dice coefficient on conclusion and header token sets. Each policy uses up to 64 earlier distinct spellings and ignores unsupported headers. During training require an approved E16 identity for each earlier theorem as well as for the target. During inference use only earlier header text and the goal. Restrict positives to direct dependencies whose qualified name matches the source record. Label other approved candidates unused. Report MRR and hits on conditional slates with at least one used and one unused candidate. Evaluate proof search only if either trained model improves MRR over recency on held-out training files.

**Proof readout.** Compare the four orderings on both earlier panels, separately for single-name apply and single-name simp, with the E24 postlude and eight slots. No backfilling or access to the target name during ranking. Apply the common safety and declaration checks after proposing. Empty slots and failures remain in the denominator. Require original cold acceptance twice and suffix replay. Report total, marginal over the original and E33 unions, cost and paired file intervals at one and eight. As a combined eight-slot policy, interleave the first four suggestions of each tactic, starting with apply. Use E39 All 4 separately to measure complementarity. The panels are development diagnostics. Do not use the sealed E37 sites. Report any disagreement between success at predicting kernel dependencies and utility as a first action.

Rebuild the training sample and models via `THREADS=1 CORES=10-11 bash track_d/cpu.sh track_d.kernel_selector`. The features use earlier headers up to their first assignment. They can misparse local bindings, notation or scoped names. Without a full namespace resolver this is an inexpensive source-text approximation. Do not credit a proposed name without a proof check.

## Training-file assessment · 13:34 UTC

All 66,972 source identities matched. After exclusions, 36,992 first goals entered the dependency inventory. At least one identifiable earlier premise occurred for 19,734 of those. The two-class criterion retained 17,539 fitting sites from 1,874 files, with 651,937 positive versus unused comparisons. Holdout comprised 1,601 sites in 192 other files. These conditional slates have a positive by construction. They do not estimate retrieval performance on arbitrary goals.

| Ranking on held-out training files | Hit 1 | Hit 2 | Hit 4 | Hit 8 | MRR |
|---|---:|---:|---:|---:|---:|
| Most recent | 662 | 923 | 1,149 | 1,362 | .570 |
| Lexical overlap | 638 | 926 | 1,208 | 1,417 | .572 |
| Eight name features | 667 | 955 | 1,201 | 1,426 | .583 |
| Plus header features | 756 | 1,058 | 1,321 | 1,488 | .640 |

The full selector raised first-hit rate from 41.3% to 47.2% versus recency. The fit MRR was .630. This passes the gate for proof checking. The serialized fit and identities are bound by SHA-256 in `track_d/kernel_actions.py`. Run `bash track_d/kernel_actions.sh` after rebuilding. The two panels share the fixed orderers, with no updates on proofs.

## E43b · Does a proposed action move the goal?

Before reading E43 proof results, freeze a state-transition diagnostic for the same 8-slot slates. Reconstruct candidate identities. Probe all unique eligible apply and simp actions at each site with the E14 rollback diagnostic. Only allowlisted scripts that pass the declaration and header checks may reach the probe. Independently check every apparent changed state in a fresh uninstrumented process. Require only unsolved-goal messages at the expected site, preserve their text privately and exclude admissions or other errors. Changed states can be harder than their parent. Never award proof credit from the probe or a remaining-goals message.

Report sites with an apparent application, a confirmed open state, and an open state whose original script went on to close under the postlude. Also count unsolved sites with a retained state for possible multistep work, excluding any postlude success in that slate. Use one, two, four and eight slots. Retain failed or timed-out probes as missing evidence in the full site denominator. Completion still requires all E43 cold checks. No new training.

## Initial development readout · 14:09 UTC

On the original panel all 292 positive scripts passed fresh suffix checks. At eight slots full versus recency reached 14 versus 8 with apply, 48 versus 45 with simp, and 55 versus 45 with interleaving. Full apply had four sites beyond E33 plus E39 All 4. Full simp added zero there. Four of the 14 apply proofs fell outside that larger portfolio, so even a low standalone rate can add useful coverage. Among the full apply successes, six had a confirmed open state before the automatic finisher. The corresponding count for simp was 21.

E43b confirmed 879 open transitions of 963 apparent changes across proposals, excluding 84 with admission warnings. Three probes timed out and 19 had no eligible action. On sites unsolved by the relevant eight slots, full apply yielded 15 confirmed single-goal openings on ten sites. Full simp yielded 348 openings on 82 sites but only 98 distinct printed states counting each site separately. This is a large gap between an apparent opportunity to act and a distinct opportunity. A printed goal match cannot establish kernel-state equivalence. The second panel is still running.

## Two-panel proof comparison

First and last slot cumulative hits out of 512 sites. Values are main / additional. Each mixed arm takes four proposals of each tactic, interleaving them. New sites are beyond E33 plus E39 All 4, a more expensive combined portfolio.

| Method | First | At eight | Beyond original controls | New sites |
|---|---|---|---|---|
| Apply recent | 4 / 7 | 8 / 13 | 2 / 9 | 1 / 8 |
| Apply overlap | 2 / 5 | 10 / 15 | 6 / 9 | 3 / 7 |
| Apply names | 6 / 6 | 11 / 15 | 5 / 10 | 4 / 9 |
| Apply full | 6 / 7 | 14 / 16 | 7 / 11 | 4 / 9 |
| Simp recent | 33 / 24 | 45 / 32 | 21 / 10 | 0 / 0 |
| Simp overlap | 34 / 21 | 47 / 33 | 21 / 10 | 0 / 0 |
| Simp names | 34 / 24 | 45 / 32 | 21 / 9 | 0 / 0 |
| Simp full | 35 / 25 | 48 / 35 | 24 / 11 | 0 / 0 |
| Mixed recent | 4 / 7 | 45 / 37 | 19 / 16 | 1 / 7 |
| Mixed overlap | 2 / 5 | 49 / 40 | 22 / 17 | 2 / 7 |
| Mixed names | 6 / 6 | 47 / 38 | 21 / 17 | 2 / 7 |
| Mixed full | 6 / 7 | 55 / 43 | 25 / 18 | 3 / 7 |

The full mix gained ten and lost zero versus recent on main, then gained seven and lost one on additional. File intervals were [0.72,3.35] and [0.19,2.28] percentage points. The latter comparison had paired exact p = .070 across the eight discordant sites. Against header overlap the mixed gains were six and three. These are many exploratory comparisons. **Most additional coverage came from including apply.** Full versus name-only apply found exactly the same number of extra sites outside the broad symbolic union. The evidence for improved kernel retrieval is stronger than the evidence for marginal new proofs.

The runs took 38,764.77 / 41,713.37 CPU seconds in 1,578.58 / 2,010.07 wall seconds under shared load. The additional panel passed 230 independent suffix checks. Apply encountered one timeout slot on main and nine across strategies on additional. Timeouts are counted as failures, including repeated appearances of cached scripts. Simp had no recorded timeout.

## State-transition audit

Of 778 apparent changes on the second panel, 730 yielded a fresh ordinary open state. Exclude 44 with admission warnings and four with other errors. Two probes timed out and 13 had no eligible proposal. Reproduce the full diagnostic with `bash track_d/kernel_transitions.sh`. Main and additional cost 5,459.44 and 5,216.87 CPU seconds in 329.57 and 316.27 wall seconds.

| At eight proposals | Apparent application | Confirmed open | Open then closed by postlude | Still open and site unsolved |
|---|---|---|---|---|
| Apply recent | 42 / 45 | 36 / 35 | 6 / 5 | 30 / 29 |
| Apply full | 58 / 59 | 44 / 42 | 6 / 7 | 38 / 35 |
| Simp recent | 145 / 144 | 103 / 106 | 18 / 11 | 77 / 92 |
| Simp full | 155 / 159 | 111 / 120 | 21 / 13 | 82 / 103 |

Count a site once per column. An applicable action can close or leave a goal unchanged. A site can have a different action that closes it directly. Increasing coverage of open states leaves a substantial gap to verified success. See [E44](../scaling/state_retrieval.md) for a bounded two-step comparison.
