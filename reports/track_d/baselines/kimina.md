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
