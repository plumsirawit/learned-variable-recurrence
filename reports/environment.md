# Environment (preflight)

- Host: ribeiro; OS: Linux-6.8.0-155-generic-x86_64-with-glibc2.39
- CPU: AMD EPYC 7763 64-Core Processor; logical CPUs (affinity): 128
- RAM total: 504 GiB; cgroup cpu.max: max 100000; memory.max: max
- GPU: NVIDIA L40S, 46068 MiB, 615.71.09
- Python 3.12.3; torch 2.15.0+cu132; CUDA (torch) 13.2; cuDNN 92600; cuda available: False
- BF16 supported: False
- Storage: home quota ~3 GiB (NFS, small) -> bulky artifacts in /tmp/lvr-spongn (ephemeral ZFS, ~5.5 TiB free at preflight)
- Disk: zfs/tmp         5.6T   27G  5.5T   1% /tmp
- Git commit: e497000
- Resource profile at preflight: low
- Shared machine: other users and a parallel session of the owner are active; see
  reports/preregistration.md 'Resource profile' for the guard rules.
- Determinism: torch.manual_seed per run; SDPA/cuBLAS BF16 kernels are not bitwise deterministic;
  results reproducible to numerical noise, data order exactly reproducible.

## Lean 4 (LVR-Prover v1), installed 2026-12-14 with owner approval

- elan in `/tmp/lvr-spongn/elan`, with toolchain `leanprover/lean4:v4.37.0-rc2`, the pin of current
  Mathlib master and repl master. The system `/usr/sepp/bin/lean` is 4.0.0-m2 from 2021: unusable.
- Mathlib project: `/tmp/lvr-spongn/lean/prover`, Mathlib rev v4.37.0-rc2, prebuilt cache, 3.3 GB.
  Caches live in `/tmp/lvr-spongn/cache`, so keep `XDG_CACHE_HOME` and `MATHLIB_CACHE_DIR` set. Home has
  only about 177 MB free.
- REPL: `/tmp/lvr-spongn/lean/repl`, commit 7cd717a. `import Mathlib` takes about 4 s. Tactic mode returns
  explicit goal states.
- Reproduce everything with `scripts/setup_lean.sh` (/tmp is ephemeral).
