#!/bin/bash
#SBATCH --job-name=lvr-c08-local
#SBATCH --time=11:45:00
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=7G
#SBATCH --tmp=60G
#SBATCH --output=track_c/runs/%j.log
# Stage only the release, source tree and compiled dependencies used on every file.
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
export C08_LOCAL="${TMPDIR:?}/track-c"
mkdir -p "$C08_LOCAL/mathlib4"
test "$(git -C "$base/mathlib4" rev-parse HEAD)" = 0c200c9b54fe785fbaeea52be8f47c60245788bc
date -Is
echo "21f6c1950765a2fcfd34d9925904fe0032f85ca0601df147037b38b3fe0a1ce6  $base/lean-4.37.0-rc2-linux.tar.zst" | sha256sum -c -
tar -C "$C08_LOCAL" --zstd -xf "$base/lean-4.37.0-rc2-linux.tar.zst"
git -C "$base/mathlib4" archive HEAD Mathlib | tar -C "$C08_LOCAL/mathlib4" -xf -
# One pass over global scratch amortizes the imports across all source files.
tr ':' '\n' < "$base/lean-path" | while read -r lib; do
  if [[ $lib == "$base/mathlib4/"* ]]; then
    # Lake also lists Cli, which has no built modules in this release cache.
    if [[ $lib == "$base/mathlib4/.lake/packages/Cli/.lake/build/lib/lean" && ! -d $lib ]]; then
      continue
    fi
    dest="$C08_LOCAL/${lib#"$base/"}"
    mkdir -p "$dest"
    rsync -a --exclude='*.hash' --exclude='*.trace' --exclude='*.ilean' "$lib/" "$dest/"
  fi
done
date -Is
if [[ $1 == pilot ]]; then
  exec bash track_c/pilot_euler.sh "${@:2}"
fi
if [[ $1 == span ]]; then
  exec bash track_c/span.sh "${@:2}"
fi
if [[ $1 == dispatch ]]; then
  exec bash track_c/dispatch.sh "${@:2}"
fi
if [[ $1 == gate ]]; then
  exec bash track_c/gate.sh "${@:2}"
fi
if [[ $1 == rewrite ]]; then
  exec bash track_c/rewrite.sh "${@:2}"
fi
if [[ $1 == replicate ]]; then
  exec bash track_c/chain.sh "$2" "${4:-}" "$3"
fi
if [[ $1 == chain ]]; then
  exec bash track_c/chain.sh "${@:2}"
fi
if [[ $1 == c00 ]]; then
  exec bash track_c/repl_check.sh
fi
if [[ $1 == guarded ]]; then
  bash track_c/prefix.sh smoke
  exec bash track_c/prefix.sh full
fi
exec bash track_c/prefix.sh "$@"
