> **RETIRED.** Pre-F2 reconstruction record only. Never run these commands to produce F2 assets.

# Rebuilding the D2 review inputs

Read the [operating limits](../reports/track_d2/ROADMAP.md) first. The [initial runbook](README.md) supplies the host, pinned environment, private restore and prerequisites through the approved blob fetch. Run the following only for a fresh authorized reconstruction. Never overwrite the live tree or use another checkout's generated files. Current private results are already present. D2 STOP, historical STOPs, the actual booking, bounded CPU job deadlines and the GPU guard remain in force. The shown timeouts assume ample remaining reservation. Never defer a job beyond expiry. Keep masks, receipts, intermediate tables and the original private inputs under mode 0700 storage. No archival deletion or service upload.

## Restore and compiler

After the initial reconstruction, export R to the newly restored meta and artifacts root. If the generated restore suffix differs on a fresh host, create a local symlink to R at the path named in frontier.A, only if absent. Revalidate historical STOP and manifests. The second read-only restore needs the same verified meta and accounting ciphertext alongside bundles 02 and 03. Follow [migration](../reports/track_d/MIGRATION.md) for the approved private remote and restore script. No weights or old training queue are needed.

```bash
set -euo pipefail
umask 077
export D=/tmp/spongn/d2
export W="$D/ready" L="$D/lean-4.37.0-rc2-linux"
export PATH="$D/env/bin:$L/bin:$PATH"
export OMP_NUM_THREADS=4 RAYON_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1
mkdir -m700 "$W" "$W/bundles"
# Populate the four specified ciphertexts only, then restore into a new subdirectory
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
```

Use this checkout for compiler imports only. The loader checks compiler identity, manifest hashes, nine revisions, top-level olean and search path. This does not attest each cached binary. Never export prompts, retrieve training text or inspect evaluation populations from this tree. Source access goes exclusively through eligible.git. Unknown Lean programs require an independently validated sandbox.

## D–F builds

Pin the code revision. Use GNU time -v for each job and retain receipts outside Git. Stop on mismatched identities. Compare deterministic outputs against [aggregate records](../reports/track_d2/ready), ignoring elapsed times. Every downstream consumer uses frozen digests. Do not regenerate expected hashes just to allow drift.

```bash
timeout 900 bash track_d2/archives.sh "$W/upstream"
timeout 900 bash track_d2/metadata.sh "$W/metadata"
timeout 360 python -m track_d2.frontier
timeout 900 python -m track_d2.replay calibrate
timeout 300 python -m track_d2.replay canary
timeout 7200 python -m track_d2.replay full
timeout 600 python -m track_d2.views dense
timeout 600 python -m track_d2.views sft
timeout 600 python -m track_d2.challenge suffix
timeout 600 python -m track_d2.intake
timeout 600 python -m track_d2.intake more
timeout 900 python -m track_d2.rights
timeout 600 python -m track_d2.bpe
RAYON_NUM_THREADS=1 timeout 1400 python -m track_d2.encode papers
timeout 1400 python -m track_d2.encode library
timeout 600 python -m track_d2.encode sft
timeout 1400 python -m track_d2.mix
timeout 1400 python -m track_d2.quality
timeout 600 python -m track_d2.schedule
timeout 1400 python -m track_d2.validate
python -m unittest track_d2.test_system track_d2.test_ready
python -m track_d2.budget
```

The current GPU rehearsal is already complete. Only while authorized and inside the remaining C guard budget, invoke `python -m track_d2.guard final`. It is restricted to two bounded trajectories, 46,346,752 parameters, three devices and 52 updates each. The 4,096 part deliberately samples the last eight global batches. Save all logs privately. Compare final tensors and counters rather than file hashes of different lineages. To re-audit the exact historical run use `python -m track_d2.checkpoint "$D/ticket-1797815595218689953"` with the recorded receipts. New runs require their own receipts, never replacement of the original. Resume only a checked parent with identical spec and verified data and index bytes in fresh processes. Ignore partial publications. The ordered reduction assumes deterministic dropout-free ranks with the same RNG. On host loss reconstruct inputs from pins, then require an independently stored complete private parent. No such disaster recovery test has occurred. No executable flag here permits larger training.

## G builds

The connector lists the private proto-lean-corpus folder. Use the folder identifier privately in FOLDER, never store tokens or remote configurations in Git. Verify the existing remote can list the three requested names. Keep partial downloads outside the source tree. Use exactly the following scoped transfer on a fresh tree. Read no excluded Drive item. Check archives against [history](../reports/track_d2/ready/history.jsonl) and the range against [review](../reports/track_d2/ready/review.json).

```bash
mkdir -m700 "$W/expansion" "$W/historical"
rc="$D/tools/usr/bin/rclone"
timeout 1500 "$rc" copy gdrive: "$W/historical" --drive-root-folder-id "$FOLDER" --max-depth 1 \
  --include 'lean-workbook.tar' --include 'numinamath-lean.tar' --transfers 2 \
  --multi-thread-streams 4 --immutable --checksum
timeout 120 "$rc" cat gdrive:goedel-pset.tar --drive-root-folder-id "$FOLDER" \
  --count 2097152 > "$W/historical/goedel-head.bin"
"$D/env/bin/pip" install --no-cache-dir --target "$W/expansion/lib" --only-binary :all: --no-deps pyarrow==20.0.0
export PYTHONPATH="$W/expansion/lib"
timeout 1400 python -m track_d2.history
timeout 1000 python -m track_d2.acquire
timeout 1000 python -m track_d2.acquire more
while read -r repo rev h file; do
  url="https://codeload.github.com/$repo/tar.gz/$rev"
  if [[ $file == set.mm ]]; then url="https://raw.githubusercontent.com/$repo/$rev/set.mm"; fi
  test ! -e "$W/expansion/$file"
  curl -fsSL --max-time 180 "$url" -o "$W/expansion/$file"
  echo "$h  $W/expansion/$file" | sha256sum -c -
done < track_d2/mathlib_extra.lock
export RAYON_NUM_THREADS=2
for step in candidates net canonical lineage ports extend books arms review; do
  timeout 1400 python -m "track_d2.$step"
done
```

Fresh survey reconstruction computes every index. On this machine the corrected survey reused matching first-pass shard indexes by hardlink. Rebuild a failed input in a separate fresh destination after checking its error. The gated Math-4+ shard remains in the lock as evidence and is skipped. The private matched inputs are little-endian uint16 matrices of shape (48000,2049), with x equal to the first 2048 and y the last 2048 columns. The arm index maps every row to one source stream offset. sources.idx points into mixed.idx, while the book offsets refer to books.idx. Keep order fixed. No concatenation across arm rows. The private file `supervised.json` stores ordered lists of row ID, offset, input length, prediction denominator and repeat index. The identical schedule is required in every arm. These are dry input builds only.
