# Programme S: rights and use terms of external material

## Goedel-Prover-V2-8B (item D teacher-scaffold pilot, director note `8925c122` §D)

Recorded 2026-12-28 23:56 CET, before any item-D use of the model.

- **Source:** Hugging Face `Goedel-LM/Goedel-Prover-V2-8B`, pinned revision `dfd02e6271a58375dfbf3ece0175277cf6b6a89a`. This is the revision recorded on swart when the model was used in the 17 December Track-B runs.
- **Weights on swart:** absent. Only the hub revision ref and the model card (`ext/goedel_card/README.md`, sha256 prefix `93acf6260300f969`) remain. The pilot needs a re-download of this same pinned public revision, unauthenticated, into owner-only `/tmp/lvr-spongn/hf`. Each file is checked against the hub's listed SHA-256 before use.
- **Licence:** Apache License 2.0, from the card metadata (`license: apache-2.0`) and its License badge. The card states no additional use terms, output restrictions or acceptable-use policy.
- **Base model:** Qwen/Qwen3-8B, which is Apache-2.0, per the card's `base_model`. No conflict was found.
- **Output use:** Apache-2.0 places no restriction on generated outputs, so using verified rewrites as internal training data for stage 2 or 3 is permitted by the licence. Any stage-3 use still needs Plum's approval (prereg §4).
- **Benchmark exposure:** the card reports miniF2F and PutnamBench results, so the model may have seen benchmark-like data. In item D, the teacher only rewrites training-split Mathlib proofs. Its outputs never touch miniF2F, PutnamBench or the dev panel.
- **Our use:** internal only.
  - Weights stay in owner-only scratch: not in home, not in git, not redistributed.
  - No fine-tuning of the teacher.
  - Public git gets aggregates only.
- **Attribution in any report:** "Goedel-Prover-V2-8B (Goedel-LM), Apache-2.0; arXiv 2508.03613".

## Alternative teacher, not selected

**BFS-Prover-V2-7B:** Apache-2.0, revision `533d59fc`, recorded in full by Prover-Euler in `reports/prover_euler/RIGHTS.md` on branch `prover-euler`.
- Not selected for item D. It is a step-level tactic policy, while item D needs whole-proof rewrites into `have`-scaffolded form, which Goedel-Prover-V2's whole-proof mode produces directly.
