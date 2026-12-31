# D1-E13 · Direct human proof supervision

E11 found 285 of 1,024 human first tactics close their theorem under the restricted grammar. E8a also showed a large gap between access to a human opener and predicting one. Before spending more teacher or student rollout compute, measure the supply of **complete verified proofs** already in the training corpus. Every proof here is a single human action. This is a practical narrow whole-proof curriculum.

Freeze acquisition before inspection. Enumerate direct theorem and lemma headers from the v2 source and trace manifest. Recheck the v2 conservative path selection, source blob identities and trace hashes. Require exact membership in the screened v2 pairs. Deduplicate by normalized goal and exclude all E2/E11 train roots by that key. Select the first 16,384 eligible sites in SHA256 order of D1-E13/path/line, or all if fewer. No replacement of rejected actions. Keep all source prefixes local. Use the E8a action grammar without the automatic finisher. Only actions that fit v1's character representation (≤127 action tokens) may enter training. Credit only two independent prefix compilations with accepted named axioms. Log rejected trajectories and CPU work. Use six single-threaded Lean workers at 32 GiB address-space limit each, with private resumable records. This is a supply measurement. Downstream experiments must separate the benefit of verification from selecting short actions and changed action frequency.

## E13a acquisition result

34,041 eligible training sites. Among the 16,384 selected, 3,880 direct proofs from 1,204 files passed twice (3,107 distinct action strings). Another 6,387 exceeded the grammar, 1,427 were too long, 4,690 failed cold checking. Direct human yield 23.68%. Cost was 29,207 CPU seconds, 4,960 wall seconds on six workers. First attempts plus replay consumed 20,550 + 9,072 summed process seconds. Every rejected action and cold compiler log remains private. Of the accepted actions, 1,988 start with simp and 1,304 with rw. The control must address that skew.

## E13b verification versus continued imitation

Freeze before training and new panel inspection. Goal is increased **standalone** proof coverage after the same automation prefix. Random-origin E7 T parents, selected peak rate 0.001, paired parent seeds 17 and 29. Reset optimizer for every arm. Each arm gets 2,000 updates of 32 examples, 100-update warmup, peak 0.0001, cosine to one tenth. AdamW settings as E7. Use the v1 alphabet on the v2 human pool, 384 goal and 127 action tokens with EOS, action loss only.

* A continues on ordinary v2 examples.
* V replaces the last eight rows of each batch by draws from the 3,880 verified complete proofs.
* M replaces those same positions by draws from a pool of equal size sampled without replacement from supported human first actions. Match V on tactic head and action length bin (16-token bins). This control may include verified examples. Record overlap. Do not assign incorrect labels or train on compiler errors. Each example is the human first action in its own context.

Use coupled draws in the common 24 rows, same replacement indices between M and V and one common hyperparameter recipe. The comparison isolates the additional effect of selecting verified examples above coarse action and length composition. Charge all of E13a to V. Completion labels are used to define the experimental M composition. Record data budget, time and measured positions. Do not promote a parent or child based on this panel.

Use the next 768 sites in the same development hash order after excluding E1–E12 sites, no human reference actions. The 2,568 remaining eligible source locations span 249 development files. This is fresh by root only. Recheck aesop and grind and compare E10 goal-name simp at one and four calls. Measure direct greedy actions from each parent and child on all residual sites, no postlude. Use E8 action grammar, 32 GiB address space and cold replay. Report additional wins over the four name calls, verified paired deltas against parent, A and M, wall and CPU costs and failure breakdowns. Separate seeds. An improvement must beat both simpler controls and survive the two paired seeds before it informs a larger study.

M and V have 2,828 of 3,880 distinct replacement examples in common (72.9%). Thus selecting on head and length already enriches the population substantially. The comparison has limited contrast. Do not interpret a tie as ruling out verification elsewhere. M and V differ by under 0.2% in total action tokens at both seeds. Common draws, order and metadata are checksummed before training.

The first E13b evaluation process completed both control groups before a Python output-directory shadowing error stopped decoding. The corrected process resumed using those verified control files. No replacement of failed slots. The seed 17 parent closed five of 687 residual goals, two beyond the four-name control. All five passed independent replay.

## E13b results

The 768 roots span 199 dev files. The common base solved 81. The first name call added 17 and four added 21. Both parents and six continuations were evaluated on the remaining 687 after the base. P denotes parent, A continued imitation, M composition-matched human actions and V complete verified human proofs. M and V share 2,828 examples among 3,880 each.

| Seed | Arm | Direct | Beyond four names | Unsupported | Decode + summed check s |
|---:|---|---:|---:|---:|---|
| 17 | P | 5 | 2 | 157 | 81 + 1329 |
| 17 | A | 6 | 1 | 142 | 86 + 1349 |
| 17 | M | 11 | 3 | 82 | 82 + 1514 |
| 17 | V | 11 | 4 | 97 | 86 + 1547 |
| 29 | P | 2 | 1 | 159 | 85 + 1321 |
| 29 | A | 6 | 1 | 152 | 86 + 1288 |
| 29 | M | 12 | 5 | 90 | 85 + 1540 |
| 29 | V | 8 | 2 | 93 | 86 + 1525 |

V gained six versus parent on each seed. V minus A was +5 and +2 with 95% file intervals [−0.14,+1.52] and [−0.35,+0.91] pp. V minus M was zero and −4, intervals [−0.67,+0.81] and [−1.16,0.00] pp. No evidence that selecting verified human actions improves on the matched tactic and length mixture. It remains plausible that modeling the composition of useful actions helps a restrictive verifier. The heavy pool overlap limits power. Account for the full 29,207 CPU seconds of inventory work when evaluating V, with the same inventory also needed to specify M in this experiment. Six fits took 0.1102 GPU hours. Second parent and children evaluation took 12,879 CPU seconds.
