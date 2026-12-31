# Where the large artifacts live

Maintained by the director. Add a line whenever a large artifact is archived or moved. Only locations and checksums go here: no contents, keys or share links.

## Public (Hugging Face)

| Artifact | Location | Digest |
|---|---|---|
| 12 Programme C pretrained policies (safetensors, no optimizer state) | `plumsirawit/LVR-Prover-v0`, revision `ded5117e` | SHA256SUMS sha256 `ad8f0c3f0bc2954b116d370c6e4ac9f66cf09c72f1b126652537836d6d37e50e` |
| 6 posttrained policies (`B2_ei_atomrep`), fine-tuned from v0 | `plumsirawit/LVR-Prover-v0-EI`, revision `14f5cb63` | SHA256SUMS sha256 `3948079754ba23b7e0efe53e9956c16476aac1dfcb4647d10e2cfedcf4caaf09` |

## Private (Google Drive, owner account)

| Artifact | Drive path | Checksums | Verified |
|---|---|---|---|
| **Programme C base checkpoints**: 12 × `pass4_step72502.pt` with optimizer state, run logs, `ENCODER_METADATA.json`. These are needed to resume or fine-tune the base models. | `gdrive:lvr-prover-artifacts/Euler-archives-20261230/programme_c_fits.tar` (6.2 GB) | tar sha256 `fa56125f3e710a557b24cd41413aaf0fa34617e6f0cbad6823899be57ac6ec26`; inner `SHA256SUMS.zahedi` sha256 `4777039550594f57487f3e988b5697b47f616f4948fbfc1179014eb97ce5f69f` (25 entries) | 31 Dec 2026, 15:43 CET, by the director: downloaded and extracted, and all 25 entries passed. Identical to the laptop copy, which was then deleted at Plum's request. |
| Training-depth ablation, 27 runs (Eagle, check-in 62) | `gdrive:lvr-prover-artifacts/` → `train_depth_ablation_20261231.tar` | sha256 `e4a4db467c22fffd37e5af50643318ba58e0d68e6d351f3787f15b8328b6a286` | 31 Dec 2026, by Eagle: `rclone check` showed 0 differences |

Eagle's Euler project area also holds `programme_c_fits.tar`.

## Still to archive

- **Robert's 6 posttrained checkpoints, as originally saved (`model.pt`, plus `stats.json` and `training.jsonl`)** are on ribeiro only, under `/tmp/spongn/robert-ei/dec31/s2_models/`. The weights are identical to `LVR-Prover-v0-EI`, but the training logs and statistics are not on Hugging Face. Archive them to Drive before the ribeiro booking ends on 8 Jan 2027.
