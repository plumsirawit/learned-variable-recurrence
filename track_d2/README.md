> **RETIRED.** Pre-F2 reconstruction record only. Never run these commands to produce F2 assets.

# D2 reproduction on zahedi

Owner-authorized D2 only. [Decisions and caps](../reports/track_d2/ROADMAP.md) and [current limits](../reports/track_d2/STATUS.md) apply. Run from this checkout on the D2 branch. Never source the historical queue or alter either historical STOP. No one-command campaign exists. All data paths below are private, host-local and disposable only by owner decision.

## Machine and setup

Ubuntu 24.04.5, CPython 3.12.3, driver 615.71.09. CUDA 13.2 PyTorch on the 13.4-capable driver. Two 32-core EPYC 9334 sockets with SMT, 503 GiB RAM, no swap. GPU 0 attaches to socket 0, GPUs 1 and 2 to socket 1, NODE between 1 and 2, SYS across sockets. Each L40S has 46,068 MiB. No NVLink edge. ZFS /tmp reported 4.6 TiB free, no dataset, reference or account quota set, about 9.77B free inodes. Temporary storage has no assured retention. Shared home had under 400 MiB free.

The live root is /tmp/spongn/d2 (0700). Keep the existing tree. Use fresh destinations for every reconstruction, never reuse incomplete outputs. The guard uses that fixed root for controls and GPU smoke inputs. Check hostname, reservation, available memory, quota, occupancy, STOP, ledger and at least 100 GiB of scratch headroom before starting a new build. During the current reservation use the existing environment. Setup below shows its construction, with D2 packages first and the pre-existing torch wheel and dependencies read-only. Nothing is installed into the other environment.

```bash
set -euo pipefail
umask 077
export D=/tmp/spongn/d2
export PATH="$D/env/bin:$PATH"
export OMP_NUM_THREADS=4 RAYON_NUM_THREADS=6 OPENBLAS_NUM_THREADS=1
# Fresh installation only
python3 -m venv "$D/env"
"$D/env/bin/pip" install --no-cache-dir numpy==2.3.5 tokenizers==0.23.3 datasketch==1.8.0
echo /tmp/spongn/venv/lib/python3.12/site-packages > "$D/env/lib/python3.12/site-packages/zahedi.pth"
python -m pip freeze | diff -u track_d2/environment.lock -
python -c 'import torch; print(torch.__version__,torch.version.git_version)'
```

[Inventory](environment.lock) records observed packages. Require 2.16.0+cu132, build 3136e671b6655d0fc6b0ac390914ce030fdb473c. For a new clean environment install those exact distributions including the CUDA build and verify import identity. No wheel mirror is implied. Stock host Lean is obsolete. Use [the pinned Linux archive](https://github.com/leanprover/lean4/releases/download/v4.37.0-rc2/lean-4.37.0-rc2-linux.tar.zst) under D. Before extraction verify SHA256 21f6c1950765a2fcfd34d9925904fe0032f85ca0601df147037b38b3fe0a1ce6. The compiler commit is 97c12b4b3a30da846df0acb6ea9bedffa21428ea. Docker Server 28.3.2 was visible. No external Lean or agent commands are authorized by this smoke.

## Restore

Follow [MIGRATION](../reports/track_d/MIGRATION.md) with only meta, accounting and receipts-00. The isolated rclone binary came from the authenticated Ubuntu package 1.60.1+dfsg-3ubuntu0.24.04.6 extracted via dpkg-deb under D/tools. Use the existing private gdrive remote. Keep the key in shared home and never log or copy it to Git. Verify pinned ciphertext **before** decryption using the linked restore.sh. In the current tree use R=$D/d01-15d592d.Er56d1uL, otherwise use its fresh printed path. Verify both STOP files against the historical digest. Unpack only selected-train-traces.tar into a new D/traces, verify the 3,760 nested files from that directory with sha256sum -c against the bundled selected-train-traces.sha256, then remove write permission on the restored and trace trees. Never use this as a D2 output directory. No D1 checkpoint required.

## Reconstruction order

These commands describe a **fresh** build. The recorded build stopped its first global duplicate pass and hardlinked completed shard indexes into screen2 for the corrected pass. Current code does both in one call. The audit and selection modules expect the exact filenames below. Launch bounded invocations only with adequate headroom and record each using GNU time -v, including failures. Check the active reservation before each invocation, set a timeout shorter than remaining time with a five-minute margin, and stop CPU tasks on D2 STOP. GPU checks run in the guard. Shell examples assume an active allocation. The CPU pipeline never grants training admission.

```bash
v="$R/artifacts/data-v2"
lean="$D/lean-4.37.0-rc2-linux/bin/lean"
tok="$D/tok/16384.json"
timeout 1200 bash track_d2/fetch.sh "$D/papers"
timeout 360 python -m track_d2.corpus "$v/pairs.json" "$D/papers/00000_arxiv-papers.jsonl.gz" "$D/tok"
timeout 300 python -m track_d2.pack formal "$v/pairs.json" "$tok" "$D/formal"
timeout 1500 python -m track_d2.screen "$D/papers" "$D/screen2" > "$D/screen.log"
RAYON_NUM_THREADS=1 timeout 3200 python -m track_d2.pack prose "$D/screen2" "$tok" "$D/prose" > "$D/prose.log"
timeout 300 python -m track_d2.audit "$D"
timeout 500 python -m track_d2.select "$D"
timeout 350 python -m track_d2.streaming "$D"
timeout 320 python -m track_d2.allowlist "$v/trace_manifest.json" "$D/eligible.git"
timeout 240 python -m track_d2.library "$v/trace_manifest.json" "$D/eligible.git" "$tok" "$D/library"
timeout 200 python -m track_d2.lean_bench "$lean"
python -m unittest track_d2.test_system
python -m track_d2.plan
```

## Smoke and restart

Use the host CUDA environment. The ordinary sandbox hides devices. The guard takes a private flock, reserves the worst case in gpu.jsonl, checks the host and cutoff, and exits on a new workload. Only the specifically authorized low-priority account can trigger a short empty-context request. Never signal other users. A crash leaves an outstanding charge. Reconcile before any retry. The same lock and ceiling cover both commands.

```bash
python -m track_d2.guard
python -m track_d2.guard recovery
# T is the first command's newly printed private ticket directory
timeout 240 python -m track_d2.sft "$T/single-2048.pt" "$D/formal" "$D/sft-new"
timeout 120 python -m track_d2.pipeline "$D/jobs-new.sqlite" "$lean" "$T/single-2048.pt" "$tok"
```

The benchmark writes immutable step images. There is no overwrite of a committed generation. A partial image or missing or incorrect receipt is unusable. Keep old generations. Resume from a verified complete parent into a new name with identical stream, model, software, world, batch, accumulation, seed and schedule. The recovery suite demonstrates this in fresh processes. Use the ordered path for exact distributed recovery. Plain DDP failed equality. All ranks use identical RNG in this dropout-free model. Future stochastic layers, samplers or uneven ranks require separate per-rank state. Checkpoint publication is synchronous. Generation and cold checking can consume committed parents independently using pipeline.py, which only permits a fixed trusted synthetic grammar, single verification worker and idempotent jobs. It cannot certify arbitrary output.

Rollback after any software, data or topology change requires a new smoke. Check receipt files, input hashes, counters, all optimizer tensors, gradients for finite norm and RNG identity. Stop before expiry. No automatic retries, scheduling, release or scale increase.
