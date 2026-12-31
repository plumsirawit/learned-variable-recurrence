# E60 · Goedel-Prover-V3 feasibility

Use only the pinned training files, data card and attribution information under local quarantine. The registered E53–E58 experiments and E59 queue are unchanged. No external commands, tools, shell histories, generation code or Lean snippets in this dataset will be executed by the audit. No new inference or training here. No validation data from V3 or locked project tasks. Keep all row-level material private.

Measure groups, tasks, distinct attempts, segments, training and total tokens, policy difficulty counts and overlap within and across rounds. Attempt to recover statements only from early, unmodified-looking challenge file observations. Treat partial, ambiguous or missing recoveries as unknown. Check names and normalized statement overlap with permitted Mathlib development and MiniF2F Valid references only. Screen for benchmark markers. Quarantine the complete family on any risk or uncertain provenance. Rely on neither the logged tool result nor a success flag for proof credit. Count the possibility of short extraction separately from independent verification.

## Decision · 20 December, 20:44 UTC

**Adopt the difficulty-selection experiment. Keep the released trajectories out of the current training mix.** The data can guide a local procedure curriculum. A billion chat tokens translate into very few immediately extractable, trustworthy short targets at the current 384-input / 127-action limit. E54 asked for new verified local training completions. A trajectory on a different mathematical problem with no replayable final file does not count as one.

### What the release establishes

The [project authors](https://princeton-pli.github.io/Goedel-Prover-V3/) report two rounds of supervised adaptation of an existing Qwen3.8-27B student on successful DeepSeek-V4.1-Flash interactions, with a student mastery cutoff of seven solves out of eight. The [versioned card](https://huggingface.co/datasets/PrincetonPLI/Goedel-Prover-V3-train/blob/2205e193110016515f81a5a799e2526910159add/README.md) describes four epochs per round, up to four teacher successes per task and assistant-turn supervision including reasoning and tool calls. It does not report a subsequent student RLVR stage. This evidence concerns a large pretrained student and different action space. Neither a from-scratch scaling result nor an EI comparison follows from it.

The [pinned code repository](https://github.com/princeton-pli/Goedel-Prover-V3/tree/9157fcfd789d2ab56a28d643e30dac4bda208489) provides the agent and verifier, while its README still lists training, task-store and decontamination code as forthcoming. The linked [mini-Lean-agent paper](https://arxiv.org/abs/2610.17331) describes the harness. The release uses Lean and Mathlib 4.34.0. Its [guard](https://github.com/princeton-pli/Goedel-Prover-V3/blob/9157fcfd789d2ab56a28d643e30dac4bda208489/mini_lean/guard.py) checks elaborated declaration fingerprints and admissions. The [second checker](https://github.com/princeton-pli/Goedel-Prover-V3/blob/9157fcfd789d2ab56a28d643e30dac4bda208489/mini_lean/comparator.py) uses version-specific Comparator tooling and the same three standard axioms as Track D. We did not independently reproduce those runs or establish which checks were applied to each released row. Ribeiro uses Lean 4.37.0-rc2 and Mathlib 0c200c9. A local port would be a separate result. Preserve the original task source and dependency hashes, reference fingerprint, final file, toolchain, and acceptance log for any future recheck. Run only selected, reviewed proof files in an isolated environment. Never replay arbitrary agent shell histories.

### Provenance

Both [training shards](https://huggingface.co/datasets/PrincetonPLI/Goedel-Prover-V3-train/tree/2205e193110016515f81a5a799e2526910159add) total 590,444,673 bytes. Verified the LFS hashes, file sizes and original Git blob identities of the two notices. The [attribution file](https://huggingface.co/datasets/PrincetonPLI/Goedel-Prover-V3-train/blob/2205e193110016515f81a5a799e2526910159add/ATTRIBUTION.md) contains project and source-specific notices. Each of 108 observed Palomar project IDs maps to a registry row. This is a linkage check. We have not independently audited every upstream grant. The aggregate is CC BY-SA 4.0, including NVIDIA Nemotron statements. Numina and Mathlib are Apache-2.0. Palomar sources carry their own Apache-2.0, MIT, CC0 or CC BY terms. The code repository's Apache license is separate. The authors report removing 72 samples for licensing.

Retain notices, lineage, canonical URLs and modification records. For any future sharing review the [CC BY-SA legal code, sections 3–4](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en), including attribution, compatible licensing of shared adaptations and database rights where applicable. Do not assume that sharing a derivative dataset and releasing trained weights have identical implications. Obtain separate rights review before any release. No redistribution, new weights or external execution here.

## Measured inventory

| Train only | Round 1 | Round 2 |
|---|---:|---:|
| Groups / task IDs | 507 / 536 | 737 / 750 |
| Attempts / segments | 1,815 / 2,733 | 2,861 / 4,693 |
| Multi-segment attempts | 671 | 1,522 |
| Incomplete segment sets | 4 | 4 |
| Numina / Nemotron / Palomar tasks | 200 / 182 / 154 | 252 / 374 / 124 |
| Reported-token sum | 362,907,119 | 636,013,347 |
| Assistant-loss sum | 233,652,590 | 338,071,939 |
| Segment length min / median / max | 2,503 / 143,834 / 217,751 | 2,822 / 152,408 / 218,964 |
| Median loss tokens | 83,390 | 71,253 |
| Attempts with detected Main.lean errors | 725 | 912 |
| Error then apparent clean exit within one segment | 711 | 859 |

Across rounds the 998,920,466 reported positions contain 571,724,529 assistant-loss positions per pass. These are sums of Qwen-template metadata. We did not retokenize the chats with Qwen. All full segments exceed 512 in the upstream units. Agent turns, reasoning, readbacks, edits and error logs are interleaved. Compaction adds repeated prefixes and summaries. We joined by task, run and copy, checked segment indices, and found 4,676 distinct attempts. Eight lack at least one expected segment. Unknown or unparseable tool links occur in 997 and 2,422 attempts respectively. Error counts are text-pattern indicators on recognized command and response pairs. An exit status cannot certify submission or identify the last edit.

All 536 round-one tasks have eight student attempts. Round two contains 544 tasks with four attempts, three with seven and 203 with eight. Maximum observed scores were 2/4, 6/7 and 6/8. These are compatible with screening some tasks early but cannot establish the exact selection algorithm. The second round also changes teacher revision, mixture and example count. Reusing a Qwen difficulty label for a small local student would not measure that student's difficulty.

## Contamination audit

82 task IDs occur in both rounds. The union has 1,204 task IDs in 1,164 groups. Recovering a single simple header from an apparent early challenge read succeeded on 1,146 IDs, giving 1,116 unique normalized statements. No authoritative statement was supplied as a separate column. For 58 IDs the parser could not recover a unique simple header. A command with several shell operations can still fool the initial-file heuristic.

Flagging whole groups identified 947 competition groups, 746 with benchmark-like references somewhere in messages or parsed tools, 56 missing statements, eight with missing segments and one development-name match. Flags overlap. A reference in a search log can be incidental. Tool outputs and calls alone contained Putnam markers on 9 / 11 tasks and MiniF2F markers on 6 / 10. The high flag rate is a reason to avoid wholesale transcript training.

The recovered statements gave no token-set Jaccard matches at .90 against visible development goals or MiniF2F Valid. A second pass split punctuation and checked 4,392 extractable original headers out of 5,847 development declarations and all 244 Valid statements, with no additional matches. Only 163 groups containing 184 tasks survived these preliminary flags. They remain quarantined. Implicit arguments, renamed variables, variants, translated problems, imported proofs and unobserved text leave uncertainty. No locked benchmark data, PutnamBench files, V3 validation or 501 reserved cases were accessed. A complete contamination clearance is unavailable.

## Short procedure audit

Inspect linked tool events offline. Insist on a whole-command, quoted here-document replacing Main.lean, an import, a simple declaration matching the recovered target name and normalized statement, a tactic proof and conservative marker and syntax screens. The following counts are tasks within each round. Some tasks recur across rounds.

| Candidate condition | Round 1 | Round 2 |
|---|---:|---:|
| Main.lean plus here-document marker | 524 | 745 |
| Narrow quoted-write syntax | 134 | 227 |
| Same-header candidate | 59 | 68 |
| Apparent subsequent clean exit | 29 | 28 |
| Candidate in unflagged group | 4 | 2 |
| Unflagged with apparent clean exit | 3 | 1 |
| Unflagged whole tail at most 127 local tokens | 0 | 0 |
| Unflagged short first tactic-shaped line | 0 | 1 |
| Unflagged observation of a goal fitting 384 | 24 | 21 |

Median measured candidate tail lengths were 2,826 and 2,546 local tokens including any file suffix. Median unsolved-goal fragments were 506 and 559. No consecutive recognized file replacements yielded a compact changed span with the required failed predecessor and short evidence. This is a deliberately low-recall extractor. It ignores patches, arbitrary file generators, opaque shell commands and cross-compaction state. A short line can require surrounding context. **Zero training pairs independently verified**. The result limits the present parser and student interface. It does not show that long trajectories contain no useful procedures.

For a better extractor request or reconstruct trusted task snapshots, complete final source and line diffs by attempt, keeping all variants in one split. Trace each accepted final proof with an instrumented, pinned Lean build. Record the focused goal, local premises, action span, successor and proof hash. Verify open successors without instrumentation and recheck every complete proof. For repairs retain a failed, replayed action and sanitized error class as masked input and the confirmed edit as target. Avoid including the teacher's private working traces, arbitrary tool text, paths or shell commands. Count independent eligible groups, branches and failed extractions before fitting.

## Reproduction

Run `track_d.gv3_fetch pilot` and then `track_d.gv3_fetch both` via the one-thread CPU wrapper. Inspect `track_d.gv3_audit pilot` on the first 64 rows of each file, then `track_d.gv3_audit full` and `track_d.gv3_windows` with `CORES=15 bash track_d/corpus.sh` and the pinned Arrow environment. Use `track_d.gv3_overlap` under the CPU wrapper. Unit tests run via the corpus wrapper with `unittest track_d.test_gv3`. Both train files, their notices, the private manifests, selected upstream code documents and the aggregate results have local SHA-256 records. The initial API metadata and upstream code inspection were untimed. The full structural scan took 160.90 CPU seconds and 160.92 elapsed. Window extraction took 50.62 CPU seconds and 50.64 elapsed. No GPU charge.
