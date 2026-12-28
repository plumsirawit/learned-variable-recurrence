# Prover-Euler: rights and use terms of external material

## BFS-Prover-V2-7B (open-weight calibration pilot, director note de5fdff7 §3)

Recorded 2026-12-28 23:45 CET, before any use of the model.

- **Source:** Hugging Face `ByteDance-Seed/BFS-Prover-V2-7B`, pinned revision `533d59fc6b5e04ae6e2c25f1d88cf921061169d0` (last modified 2025-10-09). Not gated.
- **Licence:** Apache License 2.0, as stated in the model card metadata (`license: apache-2.0`) and in its License section. The repository has no separate LICENSE file, and the card states no additional use terms or restrictions.
- **Base model:** Qwen2.5-Math-7B (Qwen/Qwen2.5-Math-7B), as stated on the card. The Qwen2.5-Math licence terms travel with derivatives; Apache-2.0 is listed for this model. No conflict was found on the card. This should be rechecked if redistribution is ever considered, but none is planned.
- **Training data (card):** Mathlib via LeanDojo, Lean GitHub repositories, autoformalized NuminaMath and Goedel-Pset. Benchmark exposure is possible, so results are a calibration, not a contrast.
- **Our use:** internal evaluation only.
  - The weights stay in owner-only scratch: not in home, not in git, not redistributed.
  - No fine-tuning.
  - Outputs are reported as aggregates only.
- **Attribution in any report:** "BFS-Prover-V2-7B (ByteDance Seed), Apache-2.0; arXiv 2509.06493".

## Lean toolchains and Mathlib (environment archives)

Official Lean 4 releases (Apache-2.0); Mathlib4, Batteries, Aesop and the other lake packages (Apache-2.0); leanprover-community/repl (Apache-2.0); yangky11/miniF2F-lean4 (MIT, as inspected by Zahedi). The archives are used only privately on Euler and are never redistributed.
