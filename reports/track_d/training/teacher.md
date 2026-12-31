# D1-E11 · Verified training supply from a step teacher

**Freeze before generation.** Use the original 1,024 E2 train roots. They already occur in the human pool. No held-out claims. A real improvement target is new, verified, short solutions beyond the human first action, the student's own rollouts and cheap automation. Start with a supply screen. Do not assume new teacher demonstrations are worth using.

## Source

[ByteDance-Seed BFS-Prover-V2-7B](https://huggingface.co/ByteDance-Seed/BFS-Prover-V2-7B/tree/533d59fc6b5e04ae6e2c25f1d88cf921061169d0) is a local Qwen2.5-Math-7B derivative. Its model card marks it Apache-2.0 and documents a Lean state followed by three colons. [Paper](https://arxiv.org/abs/2509.06493). Use only for local teacher inference. Compare all files with the Hub revision metadata before use. Existing local copy passed for 14 files, including the four LFS weight digests. Read-only access. No redistribution. The teacher may already know this Mathlib source, related evaluation roots and proofs. Treat any downstream distilled family as potentially exposed and separate it from human-only training. Never feed development or test outputs into student training.

## Method

Reconstitute each exact E2 input through its pinned training manifest, verify goal and prefix alignment, and screen before inference. Training branch only. For each of four arms collect one proposed tactic per root.

* H, original human first step. Its source proof may contain more steps.
* S, greedy from the E7 T student selected by calibration.
* B, BFS-Prover-V2-7B, greedy BF16, one tactic up to 128 tokens on the official prompt. No inherited teacher weights in the student. No output repair, skip prompts longer than the model capacity less the answer budget.
* F, a cheap baseline using simp with the longest target name from E10 or plain simp if none. Also retain the E2 union (rfl, simp, aesop, grind) as a historical diagnostic.

Use the same E8 grammar for each action, no suffix and no modifications to the original statement. E7 character limit of 127 excluding EOS. If the proposed proof would exceed it, keep it in accounting but exclude from the training supply. Reject disallowed expressions or uncheckable roots. Double-compile every successful proof in the original environment, named axiom audit, 32 GiB address-space cap, single thread. Retain every rejection and separately log effective generation cost, verification time, unique outputs, distinct successful tactics, novel solved roots, same-action imitation and yield beyond controls. Do not add to training until the outcome is reviewed. The seeded E2 screen's 50-root, five-action floor remains for standalone student iteration. For a teacher continuation require at least 50 distinct eligible verified demonstrations and 20 different tactics, including at least ten solutions beyond the fixed E2 union and F. Require a matched human-only continuation and measure the additional cost of acquiring the demos.

The rollout script processes S first with cached FP32 decoding, then B, releasing the student before loading the teacher. It validates all local teacher digests again before inference. Record valid EOS, length and unsupported outcomes separately. A truncated or invalid answer gets an empty slot. Every tactic goes through the same safety checks irrespective of source.

## Control supply

H closed 285/1,024 directly (241 distinct action strings), with 468 unsupported and 271 Lean failures. F closed 40 (33 distinct), one unsupported and 983 Lean failures. Seventeen F wins exactly matched the human action. All credited proofs replayed. Initial plus replay time was 1,375 + 677 summed seconds for H and 2,646 + 131 for F. Neither arm inherits the model-based rollouts. The single-step restriction discards many correct prefixes.

### Rollout costs

The two-source ticket used 0.0461 exclusive GPU hours. Cached scratch took 36.14 s in generation for 48,126 character tokens, 975 EOS and 49 length stops. BFS took 98.53 s in generation for 14,269 teacher tokens, 1,016 EOS and eight length stops. Respective load/setup times were 0.48 and 19.72 s. Peak allocations were 0.38 and 17.04 GB. The token units are different. No teacher weights or outputs entered training during this screen.

### E11 results

The reconciled four fixed tactics covered 98 sites. Adding the goal-identifier simplifier reached 114. The human first actions closed 200 sites beyond this union. The first attempt to read the older summary used a nested key where the stored key was at top level. The corrected report verifies all 98 against the independent E2 replay before comparing sources.

| Source | Eligible | Distinct strings | Exact human copies | Beyond fixed | Beyond fixed and H | Unique to source | Unsupported / Lean failures |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11.33M scratch | 64 | 35 | 48 | 23 | 1 | 0 | 265 / 695 |
| BFS 7B | 69 | 55 | 41 | 35 | 5 | 4 | 353 / 602 |

Both clear their prespecified acquisition floors. The student saw these train files before, and 51/64 successful actions begin with simp. BFS uses simp in 38/69 and rw in 16/69. An accepted scratch proof contains a same-leaf spelling, which does not imply a cyclic proof since it passed the original compiler twice. The stricter E15 subset excludes that pattern regardless of resolution.

Cold first-pass and replay costs were 1,906 + 162 summed seconds for scratch and 1,877 + 177 for BFS. Both arms combined used 4,069 CPU seconds with 1,041 wall seconds. At the observed utility over H and fixed controls, the single student addition cost about 2,104 generation plus serial check seconds. BFS needed about 431 per addition, excluding setup. H already supplies most of the benefits. Treat the [new-file study](novel.md) as a separate test of novelty. No E11 output goes into a student.
