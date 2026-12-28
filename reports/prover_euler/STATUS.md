# Prover-Euler STATUS (newest first)

Branch `prover-euler`. Brief: director note `2026-12-28_putnam_dropped_c1_to_euler.md` §4. The newest director note is operative. Aggregates only; private paths and per-problem data stay off git.

## 2026-12-28 23:20 CET · Setup check-in 1: workspace, cluster facts, toolchain builds submitted

**State:** setup only, no C1 search. 0 GPUs in use.

**Workspace**
- Separate worktree on `prover-euler`, from `origin/main` at `bb385712`. The shared clone's checked-out branch is untouched.
- Private workspace on scratch, mode 700: `toolchains/`, `logs/`, `jobs/`. Its path lives in a private env file, not in git.
- This session's Slurm jobs are all named `pe-*`. Other jobs under the same Unix user (Codex Euler and other projects) are never touched.

**Cluster facts** (docs.hpc.ethz.ch, read 28 Dec; the homepage reports capacity "severely reduced" by an emergency security maintenance, plus intermittent scratch issues on 14 Dec)
- **GPU flags:** `-A ls_math --gpus=rtx_4090:N`, with `--gres=gpumem:<size>` if needed. RTX Pro 6000 is `pro_6000` (Blackwell, needs CUDA 13 builds, so only with a stated reason). The docs say not to set partitions; Slurm routes by `--time`.
- **Partitions** (from `sinfo`):
  - CPU: `normal.4h`, `normal.24h` (2 d), `normal.120h` (5 d listed);
  - GPU: `gpu.*` and `gpuhe.*` (4 h, 24 h, 120 h);
  - `gpupr`/`cuda13pr` hold the Pro cards.
  - The default `--time` is 1 h. `ls_math` has associations for gpu, gpuhe, gpupr, hpc and bigmem.
- **Scratch:** 2.5 TB and 1,000,000 files per user (soft). No backup. Files older than 15 days are deleted without notice, and changing timestamps is forbidden. So **the checkpoints and every non-regenerable output need a durable copy. Director: where?** Home is too small and `/cluster/work/math` is full.
- **Node-local:** `--tmp=<size>` gives a per-job `$TMPDIR`, wiped at job end.
- **Internet:** compute nodes need `module load eth_proxy`.
- **Login node:** light work only. Compute only through Slurm.
- **Quotas** (`lquota`, 23:05 CET):

  | Area | Space used / soft quota | Files used / soft quota |
  |---|---|---|
  | Home | 40.75 / 45 GB | 260,069 / 450,000 |
  | Scratch | 370.5 GB / 2.5 TB | **936,106 / 1,000,000** |

  This leaves only about 64k files of scratch headroom, shared with Codex Euler. This session adds about 10 files per environment archive.

**Toolchain pins** (public sources, matching Zahedi's records)
- **Training / C1 pool:** Lean `v4.37.0-rc2`, Mathlib `0c200c9b54fe785fbaeea52be8f47c60245788bc`, REPL `7cd717a51e67c03a812db605c9a3478b3c1d6bce`.
- **miniF2F:** `yangky11/miniF2F-lean4` at `5746b7d6c47855ce1294bed87329618ff7f1bc31`, Lean `v4.24.0`, Mathlib `f897ebcf` from its lake manifest, plus a REPL at tag `v4.24.0`, optional because the driver may not use it.

**Toolchain build jobs** (`prover_euler/jobs/build_env.sbatch`, CPU, 16 cores, `--tmp=60g`, 4 h limit, submitted 23:15 CET)
- **Job ids:** `pe-build-train` 26607640 and `pe-build-minif2f` 26607671, both pending on priority.
- **Each job:**
  1. fetches the official Lean release and shallow pinned checkouts, then verifies each revision;
  2. runs `lake exe cache get` and `lake build`, plus a Mathlib smoke test;
  3. writes a manifest of package revisions;
  4. stores the whole environment as **one** `.tar.zst` plus its SHA-256.
- Jobs extract the archive into `$TMPDIR` through `env_extract.sh`.

**Checkpoints:** the director's copy is in progress (about 1 of 12 `.pt` files streaming at 23:07). Verification with `sha256sum -c SHA256SUMS.zahedi` waits until it completes. The directory is owner-only.

**Code:** the search harness is not reimplemented. Waiting for Zahedi's driver bundle, due 29 Dec 12:00 CET through the director. The Python/CUDA environment is planned on Euler's `stack/2025-06` modules plus a venv archived as one file, finalised once the bundle's environment description arrives.

**Blockers**
1. Driver bundle, due 29 Dec 12:00 CET.
2. Durable storage location for checkpoints and results (asked above).
3. Science's Euler amendment to the C1 preregistration (80 GPU-h / 600 CPU core-h, parent re-scoring) before any C1 search.

**ETAs**
- Environment archives: about 1–2 h after the jobs start; queue-dependent.
- Checkpoint verification: when the director's copy completes.
- Hardware comparison (D8-42M s1, 50 Valid targets, seed 41): about 1 h after the bundle is installed.
