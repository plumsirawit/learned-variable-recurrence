# Kimina 0.6B evaluation audit · 19 December 2026

The [Distill card](https://huggingface.co/project-numina/Kimina-Prover-Distill-0.6B/blob/332e8a5259d1bdfda19d7c7f339f30804813cd3a/README.md) reports 68.85% MiniF2F-test pass@32. The [RL card](https://huggingface.co/project-numina/Kimina-Prover-RL-0.6B/blob/43bb4da0e81cc9660057ced0025056eb031c6039/README.md) reports 71.30%. Both are Apache-2.0. The [team report](https://huggingface.co/blog/project-numina/kimina-prover-rl) corroborates the 2.45 percentage point difference. These are author numbers. No locked test was opened here.

Distill derives from Qwen3-0.6B with a Kimina-72B teacher. RL continues Distill. The [training recipe](https://github.com/project-numina/kimina-prover-rl/tree/main/recipe/kimina_prover_rl) uses verl, GRPO, Lean server rewards, format checking and correction turns. The team describes filtering NuminaMath-LEAN to a harder prompt set. Training rollout group size and correction metrics are distinct from final evaluation sampling. The [preview paper](https://arxiv.org/abs/2504.11354) predates this checkpoint pair. I could not establish exact release benchmark prompts, dataset revision, correction policy, Lean pins, decoding defaults and scoring code from the examples alone. Original-protocol inference remains open. Training reproduction has not been attempted.

| Component | Track B wholeproof_eval at e64c093 | Card examples and Track D decisions |
|---|---|---|
| System | User only | Distill requests expertise in mathematics and Lean 4. RL requests expertise in mathematics and proving theorems in Lean 4. Use exact individual texts in kimina.py. |
| Problem | Formal statement ending by sorry | Cards include natural language, Aesop, docstring and an open proof. Valid files lack aligned informal text. Keep source headers, remove only final sorry, omit missing problem field. |
| Chat | Model template, generation prompt | Same, pinned local tokenizer with remote code disabled. Preserve rendered prompts privately. |
| Sampling | Default 8, T 1.0, p .95, 16384 tokens | Examples use vLLM, T .6, p .95, 8096 generated tokens. Both generation configs specify k 20, EOS 151645/151643. Track D explicitly sets these with Transformers. Local caps 1024 then 4096. Neither claims equivalence to vLLM. |
| Proof | Last Lean fence, normalized substring, negative list, REPL and generated file compilation | A commented statement can pass substring matching. Reconstruct from the original file, accept a restricted tactic grammar only, compile independently, require the named declaration's axiom list to be a subset of propext, Classical.choice and Quot.sound. Rejection of unsupported syntax undercounts valid proofs. |
| Cost | Generates all, may stop checking on first success | Charge each batch once, all draws in order, all checks, no early-success censoring. Report CPU and GPU separately. |

## D0-E0 · CPU, local protocol, Valid only

Four shortest files, mathd_numbertheory_{81,252,739,200}. All four are closed arithmetic. Both models returned the same four tactics, norm_num twice and norm_num with Nat.factorial twice. All eight stopped on EOS. In all cases the original theorem checked in fresh Lean with only propext. Each bare control also solved all four. Additional verified proofs over either control were zero, so cost per additional proof is undefined.

| Method | Verified @1 | Tokens | Tokens/problem | Generation seconds | Tokens/s | Replay seconds |
|---|---:|---:|---:|---:|---:|---:|
| Distill | 4/4 | 3000 | 750 | 169.63 | 17.69 | 11.76 |
| RL | 4/4 | 2675 | 668.75 | 152.59 | 17.53 | 11.72 |
| norm_num | 4/4 | 0 | 0 | 0 | — | 11.78 |
| decide | 4/4 | 0 | 0 | 0 | — | 11.66 |

Both controls are separate cold Lean compilations per problem, about 0.34 checks/s. No public-checkpoint contamination guarantee. The easy panel and one draw cannot distinguish model quality. Equal token caps do not imply matched wall time. D0-E1 uses mixed Valid inputs. Further sampling should target the cost of new verified proofs after automation. Keep the fixed denominator and distinguish unsupported syntax, length, elaboration, timeout and rejected axiom failures.

## D0-E1 · mixed validation

Local BF16 inference on the L40S. 16 independent Valid files selected by hash, all 16 original fixtures elaborated. Preflight compiled the supplied unfinished fixtures solely for version compatibility. Only rebuilt and recompiled proofs count. The [team's benchmark documentation](https://huggingface.co/datasets/project-numina/minif2f_test/blob/main/README.md) describes corrections to formalizations. Do not assume the local release is identical. No test examples were used.

| Checkpoint | Verified @1 | Verified @4 | Tokens per theorem | Generation s | Tokens/s | Allocated peak, GiB | Check + replay, summed s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Distill | 2/16 | 5/16 | 12,478 | 559.47 | 356.85 | 8.65 | 118.43 + 49.45 |
| RL | 4/16 | 6/16 | 10,553 | 559.89 | 301.58 | 8.66 | 149.96 + 72.66 |

@1 is the first draw in each batch. The four-sample prefix estimates empirical coverage. Three attempted scripts in the RL outputs used native_decide and were rejected. All 12 Distill and 18 RL successful attempts passed a second fresh Lean compilation with axiom audit. All five Distill successes are among the six RL successes. A difference of one theorem is inconclusive. The two cheap controls solved different roots and their union solved two. Both checkpoints recovered one of those two. Beyond that union, Distill added four and RL five. Generation cost per incremental proof was about 140 and 112 GPU seconds respectively, excluding setup and verification. Peak allocator reservations reached 28.91 GiB, much larger than peak active tensors. Shared lock time for both checkpoints together was 0.313 h. Measured clocks are close under the common cap because each batch ran to a length cut. They are not a predeclared per-theorem wall limit.

**Verifier change and uncertainty.** The initial pilot filter found zero compatible scripts. It rejected all 72 completed scripts as unsupported multi-line code. The remaining 56 generations hit the token limit with no complete Lean block. We reviewed the vocabulary of the complete outputs, fixed a narrow allowed language and reran only verification with no resampling. This post hoc change is D0-E1b. Unsupported syntax can still cause false negatives. Of 64 draws per model, Distill had 33 missing blocks and 19 Lean failures. RL had 23 missing blocks, 20 Lean failures and three forbidden proofs. [Machine-readable totals](mixed.json). D0-E2 freezes this expanded grammar in advance.

## D0-E2 · more samples or longer completions?

The same 16 validation statements and E1b language. Per-theorem caps are 32,768 versus 32,384 generated tokens. Short consists of two four-draw batches. Long uses only the first seed series with a higher cutoff. All 128 longer decoded strings have their corresponding shorter first-series text as an exact prefix. Each model therefore had the chance to finish the previously cut answers. These are paired runs, not independent evidence.

| Model and draws | Verified | Unique over controls | Actual tokens | Generation seconds | Tokens/s | Check + replay seconds | Active peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Distill 8 × 4096 | 5 | 4 | 406,061 | 1,119.88 | 363 | 268.79 | 8.65 |
| Distill 4 × 8096 | 5 | 4 | 313,592 | 1,524.19 | 206 | 166.38 | 15.62 |
| RL 8 × 4096 | 7 | 6 | 346,154 | 1,119.50 | 309 | 443.71 | 8.66 |
| RL 4 × 8096 | 6 | 5 | 253,335 | 1,524.21 | 166 | 218.72 | 15.62 |

The long cap added zero theorems over four short draws. Additional short draws added one RL theorem under the frozen rules. Fewer aggregate tokens took longer on the long batches. Decode throughput includes padding and finished rows waiting for other outputs. These numbers describe this batching implementation. They are not a matched-wall-clock result, and a single theorem on 16 validation examples cannot settle the general allocation question. [Eight short](short8.json) · [Four long](long4.json).

**Sensitivity to syntax.** Of the original 128 samples in E1, 72 completed. Their vocabulary informed the E1b grammar. This favors continuations of the first draws. Twenty new outputs in E2 had previously unseen syntax, 13 short and seven long. A post hoc review added only the observed vocabulary and reran those slots. Three extra Distill scripts verified twice. Two duplicate an already counted theorem. One adds amc12a_2017_p7. Expanded Distill short coverage is 6/16 (five beyond controls), RL stays 7/16. Long coverage did not change. The amended estimate does not replace the frozen table.

Combined measured GPU occupancy for E1 plus both additions was 1.4751 hours. Given the limited new coverage, defer pass@32. Improving general verification coverage and batching has higher priority than multiplying the draw count on this small panel.
