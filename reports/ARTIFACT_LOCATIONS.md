# Where the large artifacts live

Maintained by the director. Add a line whenever a large artifact is archived or moved. Only locations and checksums go here: no contents, keys or share links.

## Public (Hugging Face)

| Artifact | Location | Digest |
|---|---|---|
| 12 Programme C pretrained policies (safetensors, no optimizer state) | `plumsirawit/LVR-Prover-v0`, revision `ded5117e` | SHA256SUMS sha256 `ad8f0c3f0bc2954b116d370c6e4ac9f66cf09c72f1b126652537836d6d37e50e` |
| 6 posttrained policies (`B2_ei_atomrep`), fine-tuned from v0 | `plumsirawit/LVR-Prover-v0-EI`, revision `14f5cb63` | SHA256SUMS sha256 `3948079754ba23b7e0efe53e9956c16476aac1dfcb4647d10e2cfedcf4caaf09` |
| LVR-FormalMath v0.6 (freeze-01): 2,147,143,359 unique supervised characters, 10 configs | `plumsirawit/LVR-FormalMath-v0.6` (dataset), revision `65426d5b9facc3b0e86ef92d264261ead991711e` | file digests in the release record on `lvr-formalmath-euler` (`proto-lean-corpus`, af33817); Drive mirror and Euler PROJECT backup `/cluster/project/math/spongnakintr/lvr-v06/` signed off by Cobra |

## Private (Google Drive, owner account)

| Artifact | Drive path | Checksums | Verified |
|---|---|---|---|
| **Programme C base checkpoints**: 12 × `pass4_step72502.pt` with optimizer state, run logs, `ENCODER_METADATA.json`. These are needed to resume or fine-tune the base models. | `gdrive:lvr-prover-artifacts/Euler-archives-20261230/programme_c_fits.tar` (6.2 GB) | tar sha256 `fa56125f3e710a557b24cd41413aaf0fa34617e6f0cbad6823899be57ac6ec26`; inner `SHA256SUMS.zahedi` sha256 `4777039550594f57487f3e988b5697b47f616f4948fbfc1179014eb97ce5f69f` (25 entries) | 31 Dec 2026, 15:43 CET, by the director: downloaded and extracted, and all 25 entries passed. Identical to the laptop copy, which was then deleted at Plum's request. |
| Training-depth ablation, 27 runs (Eagle, check-in 62) | `gdrive:lvr-prover-artifacts/` → `train_depth_ablation_20261231.tar` | sha256 `e4a4db467c22fffd37e5af50643318ba58e0d68e6d351f3787f15b8328b6a286` | 31 Dec 2026, by Eagle: `rclone check` showed 0 differences |

Eagle's Euler project area also holds `programme_c_fits.tar`.

## Owner laptop (`~/Documents/lvr-run/`), copied 31 Dec 2026

Copied off the UZH hosts' `/tmp` (not durable) by the director, and verified against sha256 computed on the source host. Mirror these to Drive when convenient.

| Artifact | File | sha256 |
|---|---|---|
| Science learning pilots 1–2: checkpoints, views, search aggregates (swart) | `science-20261231a.tar.gz` (1.53 GB) | `bfdc034720da91eaf32f17fec6603dd0173610a5bb8c5af5265cc461d0734cf0` |
| F4 labels, fine-tunes, gate and panel (swart) | `science-20261231b-f4.tar.gz` (0.37 GB) | `c0c85b6e85a4c771bf38519b5d8a788676dfc919991cca6dfbd37fdd7d036e38` |
| F2 search results (swart) | `science-20261231c-f2.tar.gz` (0.8 MB) | `95debd260557c84097f1ae0d0a0e12a12d2f445f1865a22977866374ecab0111` |
| F1–F3 follow-on runs, revisions 3–4: 35 checkpoints, logs, sweeps (zahedi `runs-v3`) | `zahedi-followons-runs-v3-20261231.tar` (701 MB, 1,269 entries) | `3ec1d845312099e29559a2fd27170d4b95e436bfffd4a369886e5e7cff13f42c` |

## Still on the UZH hosts

- **zahedi:** the protected evaluation store, review and custody receipts, and working copies, listed in Zack's chapter inventory (`reports/track_d2/programme_c/2026-12-31_chapter_inventory.md`). They are indexed by three private manifests (56,837 files, verified 31 Dec 22:37). Keep them quarantined; archive only by the approved private custody route.
- **swart:** the website Lean worker and playground (`/tmp/spongn/leanbox/`) run there until Plum decides a migration. Sources are in `scripts/website_lean/` on main.

## Still to archive

- **Robert's 6 posttrained checkpoints, as originally saved (`model.pt`, plus `stats.json` and `training.jsonl`)** are on ribeiro only, under `/tmp/spongn/robert-ei/dec31/s2_models/`. The weights are identical to `LVR-Prover-v0-EI`, but the training logs and statistics are not on Hugging Face. Archive them to Drive before the ribeiro booking ends on 8 Jan 2027.
