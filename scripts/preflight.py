#!/usr/bin/env python3
"""Write reports/environment.md (non-sensitive: no other users' identities or paths)."""
import os
import platform
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.resources import REPO, current_caps, mem_total_gib, ncpus  # noqa: E402


def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"n/a ({e})"


import torch  # noqa: E402

lines = ["# Environment (preflight)", "",
         f"- Host: {platform.node()}; OS: {platform.platform()}",
         f"- CPU: {sh('lscpu | grep \"Model name\" | cut -d: -f2').strip()}; logical CPUs (affinity): {ncpus()}",
         f"- RAM total: {mem_total_gib():.0f} GiB; cgroup cpu.max: {sh('cat /sys/fs/cgroup/user.slice/user-$(id -u).slice/cpu.max')}; memory.max: {sh('cat /sys/fs/cgroup/user.slice/user-$(id -u).slice/memory.max')}",
         f"- GPU: {sh('nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader')}",
         f"- Python {platform.python_version()}; torch {torch.__version__}; CUDA (torch) {torch.version.cuda}; cuDNN {torch.backends.cudnn.version()}; cuda available: {torch.cuda.is_available()}",
         f"- BF16 supported: {torch.cuda.is_available() and torch.cuda.is_bf16_supported()}",
         f"- Storage: home quota ~3 GiB (NFS, small) -> bulky artifacts in /tmp/lvr-spongn (ephemeral ZFS, ~5.5 TiB free at preflight)",
         f"- Disk: {sh('df -h /tmp | tail -1')}",
         f"- Git commit: {sh('git -C ' + str(REPO) + ' rev-parse --short HEAD')}",
         f"- Resource profile at preflight: {current_caps().profile}",
         "- Shared machine: other users and a parallel session of the owner are active; see",
         "  reports/preregistration.md 'Resource profile' for the guard rules.",
         "- Determinism: torch.manual_seed per run; SDPA/cuBLAS BF16 kernels are not bitwise deterministic;",
         "  results reproducible to numerical noise, data order exactly reproducible.",
         ""]
(REPO / "reports" / "environment.md").write_text("\n".join(lines))
print("\n".join(lines))
