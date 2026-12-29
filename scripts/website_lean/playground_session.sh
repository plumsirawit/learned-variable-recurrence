#!/bin/bash
# LVR playground: one sandboxed Lean language server per browser session.
# Replaces lean4web's server/bubblewrap.sh; server/index.mjs runs it with the project path.
# Limits: at most MAX sessions on this host (flock slots), 8 GB memory, 2 cores, 64 MiB files,
# a wall-clock cap, no network, read-only Mathlib, a private 256 MiB /tmp.
set -u
BOX=${LVR_LEANBOX:?set LVR_LEANBOX to the install directory}
ENV=$BOX/env/pe-env
TC=$ENV/toolchain
M=$ENV/mathlib4
MAX=${LVR_PLAYGROUND_SESSIONS:-6}
WALL=${LVR_PLAYGROUND_WALL:-3600}
SLOTS=$BOX/playground/slots
PROJ="$(realpath "$1")"

slot=
for i in $(seq 1 "$MAX"); do
  exec 9<"$SLOTS/$i" || continue
  if flock -n 9; then slot=$i; break; fi
  exec 9<&-
done
if [ -z "$slot" ]; then echo "lvr-playground: all $MAX sessions busy" >&2; exit 75; fi
echo "lvr-playground: session on slot $slot" >&2

SRC="$M"
for p in "$M"/.lake/packages/*; do SRC="$SRC:$p"; done
SRC="$SRC:$TC/src/lean"

ulimit -t 3600
LIMIT=(systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 -p TasksMax=1024 -p CPUQuota=200% --)
"${LIMIT[@]}" true 2>/dev/null || LIMIT=(prlimit --as=$((24 << 30)) --)
exec "${LIMIT[@]}" prlimit --fsize=$((64 << 20)) -- timeout -k 10 "$WALL" bwrap \
  --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv \
  --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --symlink usr/bin /bin --symlink usr/sbin /sbin \
  --ro-bind /etc/localtime /etc/localtime \
  --proc /proc --dev /dev --size $((256 << 20)) --tmpfs /tmp \
  --ro-bind "$ENV" "$ENV" --ro-bind "$PROJ" "$PROJ" --chdir "$PROJ" \
  --setenv PATH "$TC/bin:/usr/bin:/bin" --setenv HOME /tmp --setenv LANG C.UTF-8 \
  --setenv LEAN_NUM_THREADS 4 \
  --setenv LEAN_PATH "$(cat "$BOX/playground/lean_path")" --setenv LEAN_SRC_PATH "$SRC" \
  lean --server
