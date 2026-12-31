# Active withdrawal · 21 December 2026 03:16 UTC

[Seed 29 and all tokenized descendants of the first direct vocabulary are quarantined](../reports/track_d2/night/ORIGIN.md). The old GREEN descriptions and restore instructions below are historical. Do not override revocations to inspect, train, fit, score or stage an old pack. Preserve evidence. Check for explicit or ambiguous model contributions in addition to grants. Treat unresolved assistance as a hold. No launches under the spent 126M authorization. Standing F2, rights, closed evaluations and branch constraints continue. Use only the [direct v3 runbook](../reports/track_d2/night/V3.md) for the new input snapshot.

# D2 release-oriented Green reproduction

## Completed demonstrator · CPU checks only

The single launch and reviewed continuation are closed. Preserve the private run directory, both logs, original environment, rights graphs and inputs. With the pinned environment on zahedi during the reservation, STOP clear and four CPU threads, run the following read-only checks. Compare JSON with [result](../reports/track_d2/demo/result.json), [review](../reports/track_d2/demo/clip_review.json) and [coverage](../reports/track_d2/demo/coverage.json) respectively. Keep the original logs and timing records unchanged. Stop on missing inputs, hash changes, differences or revocation. A successful inspection grants no permission for reuse.

~~~bash
timeout 180 python -m track_d2.demo_inspect
timeout 120 python -m track_d2.demo_review
timeout 120 python -m track_d2.demo_coverage
python -m unittest track_d2.test_demo
~~~

## Input reproduction

The [owner rights amendment](../reports/track_d2/RIGHTS.md) supersedes historical builders, the previous pack, vocabulary, checkpoints and their launch commands. The owner subsequently authorized one fresh [126.64M demonstrator](../reports/track_d2/PROPOSAL.md). Use the pinned host environment and training-only restore described below. Only the reviewed GREEN direct release graph may supply run inputs. The Track E pilot stays separate. Do not run old fitting or packing commands.

## Audit and rebuild

On zahedi in the D2 worktree, umask 077, use private write-once local destinations. Keep the verified historical F2 source, attribution, module replay, manifests and four images read-only in substance. No compiler checkout text enters the model. Use the environment exports under Restore. Run only during reservation with D2 STOP clear and under bounded timeouts. The following assumes fresh output directories, with A and G set to new paths on local storage.

~~~bash
python -m unittest track_d2.test_system track_d2.test_ready track_d2.test_review track_d2.test_f2 track_d2.test_release
python -m track_d2.release_audit "$A"
python -m track_d2.green_pack "$A" "$G"
python -m track_d2.green_verify "$A" "$G"
python -m track_d2.e_review "$A" "$A/logic.json"
python -m track_d2.e_stage "$A" "$G" "$E_STORE" "$NEW_STAGE"
~~~

Compare the aggregate results to [receipts](../reports/track_d2/f2) in order, respectively rights, green, green_verify, the pinned local review digest in staged and the staged record. Abort on drift. The final two checks require the private approved three-identifier membership document and exact accepted E store. E uses a separate environment. Do not install its code or dependencies in D2. Pack creation needs neither E nor the producer. A second clean rebuild must match before adoption. The pre-F2 quarantine index is reproducible from existing private historical receipts using release_legacy with a fresh destination file. It grants no use.

## Historical host setup and restore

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

[Inventory](environment.lock) records observed packages. Require 2.16.0+cu132, build 3136e671b6655d0fc6b0ac390914ce030fdb473c. For a new clean environment install those exact distributions including the CUDA build and verify import identity. No wheel mirror is implied. Stock host Lean is obsolete. Use [the pinned Linux archive](https://github.com/leanprover/lean4/releases/download/v4.37.0-rc2/lean-4.37.0-rc2-linux.tar.zst) under D. Before extraction verify SHA256 21f6c1950765a2fcfd34d9925904fe0032f85ca0601df147037b38b3fe0a1ce6. The compiler commit is 97c12b4b3a30da846df0acb6ea9bedffa21428ea. Docker Server 28.3.2 was visible. The checker is for trusted library sources and fixed controls only.

## Restore

Follow [MIGRATION](../reports/track_d/MIGRATION.md) with only meta, accounting and receipts-00. The isolated rclone binary came from the authenticated Ubuntu package 1.60.1+dfsg-3ubuntu0.24.04.6 extracted via dpkg-deb under D/tools. Use the existing private gdrive remote. Keep the key in shared home and never log or copy it to Git. Verify pinned ciphertext **before** decryption using the linked restore.sh. In the current tree use R=$D/d01-15d592d.Er56d1uL, otherwise use its fresh printed path. Verify both STOP files against the historical digest. Unpack only selected-train-traces.tar into a new D/traces, verify the 3,760 nested files from that directory with sha256sum -c against the bundled selected-train-traces.sha256, then remove write permission on the restored and trace trees. Never use this as a D2 output directory. No D1 checkpoint required.

Use the read-only raw source and compiler setup below on an empty host only. The fixed paths and Lean search path digest are part of the pin. If a fresh restore suffix differs, create the alias named in frontier.A only if absent. Never redirect an existing directory. Restore bundles 02 and 03 separately with the verified meta and accounting ciphertexts under W/bundles. Only the approved Mathlib raw blobs, D1 training identities, checked formal traces and decoded term renderings can supply model text. The compiler checkout supplies imports only.

~~~bash
set -euo pipefail
umask 077
export D=/tmp/spongn/d2
export R="$D/d01-15d592d.Er56d1uL" W="$D/ready" L="$D/lean-4.37.0-rc2-linux" F="$D/f2"
export PATH="$D/env/bin:$L/bin:$PATH"
export OMP_NUM_THREADS=4 RAYON_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1
python -c 'from track_d2.guard import check; check()'
# Only on an empty rebuild, after the first restore and trace verification above
timeout 320 python -m track_d2.allowlist "$R/artifacts/data-v2/trace_manifest.json" "$D/eligible.git"
mkdir -m700 "$W" "$W/bundles"
# Populate only the named verified ciphertexts before this restore
bash reports/track_d/migration/restore.sh "$W/bundles" "$W/bundles" bundles-02 bundles-03
(
  cd "$W"
  export XDG_CACHE_HOME="$W/cache" MATHLIB_CACHE_DIR="$W/cache/mathlib" LEAN_NUM_THREADS=12
  git clone -q --depth 1 --branch v4.37.0-rc2 --no-checkout https://github.com/leanprover-community/mathlib4.git runtime
  cd runtime
  test "$(git rev-parse HEAD)" = "$(cat "$R/meta/MATHLIB_COMMIT")"
  git checkout -q HEAD -- Cache lakefile.lean lake-manifest.json lean-toolchain LICENSE Mathlib.lean Mathlib
  timeout 1200 lake exe cache get Mathlib
  lake env printenv LEAN_PATH > ../lean.path
)
python -c 'from track_d2.replay import runtime; assert runtime()==9'
~~~

The runtime checks the compiler, dependency revisions, search path, manifests and top-level olean. It does not attest every cached binary. Keep the working build untouched. For all reconstruction commands use a bounded timeout shorter than remaining reservation minus at least five minutes, check STOP and record GNU time -v privately. Compare the last JSON line of each stage with the [frozen receipts](../reports/track_d2/f2) excluding elapsed time. Stop on drift, never replace expected hashes to force acceptance. Job names correspond to the [ledger](../reports/track_d2/ledger.tsv). Use the same thread counts. The live host needs no reconstruction.

## Historical extraction record · commands retired

~~~bash
mkdir -m700 "$F"
lean -c "$F/parser.c" track_d2/F2.lean
leanc -O2 -DNDEBUG -c -o "$F/parser.o" "$F/parser.c"
cc -o "$F/parse" "$F/parser.o" -L"$L/lib/lean" -lleanshared -Wl,-rpath,"$L/lib/lean"
echo "da427b08a917d6144de1904008e2c679fde0209a9ec1d3e0dcec5bea9db08a01  $F/parse" | sha256sum -c -
timeout 300 python -c "from track_d2.frontier import inventory, ROOT; inventory(ROOT/'f2/input')"
timeout 240 python -m track_d2.f2_scan sample
timeout 3600 python -m track_d2.f2_scan
timeout 3600 python -m track_d2.f2_replay
timeout 600 python -m track_d2.f2_challenge
timeout 900 python -m track_d2.f2_data
timeout 1200 python -m track_d2.f2_bpe
timeout 300 python -m track_d2.f2_bpe repeat
timeout 600 python -m track_d2.f2_pack
~~~

Link with the system C compiler and the pinned shared Lean runtime. The initial static build could not use the required parser extensions reliably. Use the final fitting partition directly. The historical undersized fitting attempt was preserved separately. All outputs are private and write-once. Never feed a failed build into another stage.

## Read-only checks on the current host

Use the environment variables above from the repository root. The following checks require no GPU, development examples or network. The public unit tests and cost model need only the checkout and environment. The other checks require the private materials.

~~~bash
python -m unittest track_d2.test_system track_d2.test_ready track_d2.test_review track_d2.test_f2
python -m track_d2.f2_cost
python -m track_d2.f2_audit
python -m track_d2.f2_overlap
python -m track_d2.f2_diversity
python -m track_d2.f2_plan
python -m track_d2.f2_recover "$F/run-1797818112794384992"
~~~

## Historical smoke recovery boundaries · launch retired

The only guarded GPU entrypoint is `python -m track_d2.guard f2`. The recorded rehearsal is complete. No rerun is needed. Never invoke individual workers. Before any authorized repeat verify the actual reservation, fresh run ID, cumulative GPU journal, exclusive lock and available devices. Empty contexts for the agreed low-priority jobs only, release within 60 seconds if they do not yield. Any unexpected workload, STOP, drift or inability to reserve causes a stop. Keep failed attempts in the ledger. No communications or signals to other users.

The guard writes a charge reservation before taking devices. The parent process launches one control and a split trajectory in separate processes. Only accept immutable receipt-backed images at complete steps. The split path loads dense step 16, resets AdamW at step 40, saves again at 46 and ends at 52. Check the token, file, code, world size, seed, RNG and data cursor identities. Rank RNG is shared in this deterministic dropout-free configuration. The CPU inspector uses the recorded run's exact receipt chain and compares all tensors, optimizer slots, RNG state and cursor to the uninterrupted endpoint. Do not trust partial images, revert to an older objective or stitch trajectories together. New stochastic operations would require independent rank RNG coverage.

An unexpected interruption is fail-stop. No automatic recovery of arbitrary runs, no resume across a changed build and no larger-model launcher. Preserve every interrupted directory, including partial files. Account for outstanding charges and revalidate available budget and artifacts before any fresh authorized attempt. The 126M plan is a CPU-only schedule and cost calculation. Its authorization is separate.

## Screened incremental candidate · 21 December 2026

The owner renewed frozen verification and repacking under the existing reservation only. The confirmed reservation ends at 00:00 CET on 1 January 2027. Stop by 31 December 2026 at 22:55 UTC or earlier on any applicable stop, revocation, budget limit or reservation expiry. Leave day-scoped workers closed. The renewed [frozen verifier](frozen.py) checks the two v7 trees and the original immutable trace evidence. Run `python -m track_d2.screened_verify` for the v7 mask and cursor rehearsal. No old worker or optimizer is required. Keep the previous snapshots read-only. Check headroom and remaining CPU hours in the [ledger](../reports/track_d2/ledger.tsv) before starting.

Use the pinned D2 Python environment on zahedi with CUDA hidden, four Rayon threads and one BLAS thread. Use a private umask. First verify current reservation, STOP controls, the [v7 parents](../reports/track_d2/SCREENED.md), and [E original-proof reconstruction](https://github.com/plumsirawit/learned-variable-recurrence/blob/36952cd/track_e/README.md). The [supply report](../reports/track_d2/SUPPLY.md) and [rights graph](../reports/track_d2/lineage.json) bind the immutable parents. No model entry point.

1. Use `python -m track_d2.scale_store scale_y` for incremental append and `python -m track_d2.scale_store scale_z` for a fresh joint reconstruction. Both must produce the same final SHA. Existing destinations resume. Separate fresh destinations are required after format, positive input, vocabulary or source-order changes. Preserve superseded and failed attempts. The loader checks the active E decision, two receipt copies, source pins, positive roles, exact rendered bytes, reversible tokenization and response boundaries. A newly reviewed offer requires a new explicit positive parent and objective adapter. Never append incoming payloads directly.
2. `python -m track_d2.supply_live` verifies both builds, rechecks the three logical reader partitions at interior cut points and prints aggregate JSON. Compare with [supply.json](../reports/track_d2/supply.json). Update the snapshot pin and acquisition measurements only after a new reviewed handoff and comparison of fresh and appended builds. Do not overwrite any earlier manifest or checkpoint.
3. The storage library accepts blocks of admitted records. Source views are read in at most 1,024-row batches with a 1 MiB soft byte target and 256 KiB record limit. A single writer tracks input position, parent order, exact deduplication and shard references in a private SQLite database. Each file is immutable and content-addressed. File and directory fsync precede the transaction commit. On interruption retry from the last committed offset. A published but uncommitted object may be reused by hash. Preserve unmatched files. Verify a suspected catalog against a fresh reproduction. Keep the trusted final digest outside the store.
4. Shard headers are two little-endian uint32 values for length and first answer token. Tokens use uint16 little endian. A zero start marks dense LM. Supervision predicts targets from the stored start through EOS. Shift once for causal labels. Select exactly one role per reader. Separate grants enable two distinct views of each E declaration. Restrict dense reads to parent zero for the proposed direct-only experiment. No view is automatically selected for training. `shards.read` takes an already validated manifest pin. Record its next cursor only after consumption together with model, optimizer, RNG and any buffered partial batch. Resume only with the same snapshot, role, rank and world size. Ranks own disjoint chunks and can end unevenly. Synchronize tail weights and steps before any future DDP integration. This test exercised CPU data recovery, without a model restart.
5. `python -m unittest track_d2.test_shards track_d2.test_roster_check` includes process death between publication and commit, corrupt bytes, changed ancestry, duplicates and every cut of a small distributed fixture. The separate `track_d2.shard_stress` module takes synthetic_1 or synthetic_2 in fresh private namespaces only. It never joins a model snapshot. Each benchmark represents two half-million-record parents, 500 chunks, two billion numeric positions and about 4.06 GB logical storage. The uniform fixture uses deterministic draws over 8,192 possible IDs. These are storage tests only. Memory in the shard layer is bounded by block size, SQLite page cache and chunk metadata. The v7 audit, unsharded producer offers and upstream screening still have independent working sets. Continue using small immutable producer batches.

Use `python -m track_d2.proof_lengths` for exact pre-holdout length counts on both builds, including EOS. The earlier reporting-only intake can be reproduced with `python -m track_d2.intake_report <E-reports> <D2-reports>` against public metadata at E 8749e4e and D2 fc88561 respectively. It grants no access to a training loader.

For the matched comparison, `python -m track_d2.study_views` derives immutable pre-holdout manifests and verifies both copies against [the recorded counts](../reports/track_d2/study_views.json). These exclude the overlapping E dense pass. Distinct snapshot keys prevent cursor exchange. Recompute after holdout before any authorized study. No optimizer or model is loaded.

## Private Track E transport

Use [the consumer protocol](https://github.com/plumsirawit/learned-variable-recurrence/blob/2f08ec1/reports/track_e/TRANSPORT.md). Only use the locally authored companion E worktree on the verified revision. Set PYTHONPATH to that worktree and LVR_E_ENDPOINT privately to the provisioned machine-local endpoint. Keep CUDA hidden, umask 077 and one BLAS thread. Never put values of these private variables in Git. Recheck the remaining ledger, host, reservation, STOPs and available space. Use an external 120-second timeout with a four-core affinity cap. Record the observed resource charges and result even after failure. No automatic continuation or trust changes.

Run `python -m track_d2.transfer confirm <reply-digest>` with the independent producer handoff digest. Then use `probe` with that same digest to test direct SSH once credentials are available. Use `scp` with a published transport digest only after the probe succeeds. If direct access is unavailable, use `scratch` with a published transport digest only after the reciprocal shared test succeeds. No automatic route fallback. Receipts give zero training or screening authority. Preserve every source, prior snapshot and failure. Inspect the separate quarantine with the existing E reader before accepting any delivery. No home staging, agent forwarding or scheduler changes.

For a [renewed scratch exchange](https://github.com/plumsirawit/learned-variable-recurrence/blob/e7b5588/reports/track_e/TRANSPORT.md), set LVR_E_ENDPOINT to the new private local endpoint and LVR_E_ARCHIVE to the original sibling endpoint. Confirm the new published reply as above and communicate reciprocal confirmation. After a delivery is published, use `python -m track_d2.transfer renewed <transport-digest>` under the same bounds. It checks both endpoints, compares peer identities and fresh challenge digests, and stages into the existing archive. The original scratch area is unnecessary. A synthetic challenge alone does not enable transfers.
