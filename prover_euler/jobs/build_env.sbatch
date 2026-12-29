#!/bin/bash
# Build one pinned Lean/Mathlib environment in node-local $TMPDIR and store it
# as a single zstd tar archive (file-count quota). Usage:
#   PE_ROOT=<private workspace> sbatch --export=ALL,PE_ROOT,ENV=train|minif2f build_env.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-build-env
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=60g
#SBATCH --time=04:00:00
set -euo pipefail
: "${PE_ROOT:?}" "${ENV:?}"
module load eth_proxy
umask 077
OUT="$PE_ROOT/toolchains"; mkdir -p "$OUT"
W="$TMPDIR/pe-env"; mkdir -p "$W"; cd "$W"
log(){ echo "[$(date -Is)] $*"; }

case "$ENV" in
  train)   LEAN=v4.37.0-rc2
           MATHLIB=0c200c9b54fe785fbaeea52be8f47c60245788bc
           REPL=7cd717a51e67c03a812db605c9a3478b3c1d6bce ;;
  post)    LEAN=v4.37.0-rc2      # C1 diagnosis D2 (Science spec 89d713a7): post-pin Mathlib, same toolchain + REPL
           MATHLIB=e06742a856ec7fa2ad4378f30e32e500e9015b08
           REPL=7cd717a51e67c03a812db605c9a3478b3c1d6bce ;;
  minif2f) LEAN=v4.24.0
           MINIF2F=5746b7d6c47855ce1294bed87329618ff7f1bc31
           REPL_TAG=v4.24.0 ;;
  *) echo "unknown ENV $ENV"; exit 2 ;;
esac

fetch_rev(){ # url dir rev  -> shallow checkout of one commit, keeps .git
  git init -q "$2"; git -C "$2" remote add origin "$1"
  git -C "$2" fetch -q --depth 1 origin "$3"; git -C "$2" checkout -q FETCH_HEAD
  test "$(git -C "$2" rev-parse HEAD)" = "$3" || { echo "rev mismatch $2"; exit 3; }
}

log "toolchain $LEAN"
V=${LEAN#v}
curl -fsSL -o lean.tar.zst "https://github.com/leanprover/lean4/releases/download/$LEAN/lean-$V-linux.tar.zst"
sha256sum lean.tar.zst | tee lean.tar.zst.sha256
mkdir toolchain && tar --zstd -xf lean.tar.zst -C toolchain --strip-components=1 && rm lean.tar.zst
export PATH="$W/toolchain/bin:$PATH" ELAN_HOME=/nonexistent
lean --version | tee lean.version

if [ "$ENV" = train ] || [ "$ENV" = post ]; then
  fetch_rev https://github.com/leanprover-community/mathlib4.git mathlib4 "$MATHLIB"
  grep -q "$LEAN" mathlib4/lean-toolchain || { echo "toolchain mismatch: $(cat mathlib4/lean-toolchain)"; exit 4; }
  (cd mathlib4 && lake exe cache get && lake build Mathlib 2>&1 | tail -3)
  fetch_rev https://github.com/leanprover-community/repl.git repl "$REPL"
  (cd repl && lake build 2>&1 | tail -3)
  PROJ=mathlib4
else
  fetch_rev https://github.com/yangky11/miniF2F-lean4.git miniF2F-lean4 "$MINIF2F"
  grep -q "$LEAN" miniF2F-lean4/lean-toolchain || { echo "toolchain mismatch"; exit 4; }
  (cd miniF2F-lean4 && lake exe cache get && lake build 2>&1 | tail -3)
  git clone -q --depth 1 --branch "$REPL_TAG" https://github.com/leanprover-community/repl.git repl \
    && (cd repl && git rev-parse HEAD > ../repl.rev && grep -q "$LEAN" lean-toolchain && lake build 2>&1 | tail -3) \
    || echo "WARN: REPL $REPL_TAG not built (driver may not need it)"
  PROJ=miniF2F-lean4
fi

log "smoke test"
printf 'import Mathlib\nexample : (2:ℕ) + 2 = 4 := by norm_num\n' > smoke.lean
(cd "$PROJ" && lake env lean ../smoke.lean) && echo SMOKE_OK | tee smoke.result

{ echo "env=$ENV"; echo "lean=$(head -1 lean.version)"; cat lean.tar.zst.sha256
  for d in mathlib4 miniF2F-lean4 repl; do [ -d $d/.git ] && echo "$d=$(git -C $d rev-parse HEAD)"; done
  for p in "$PROJ"/.lake/packages/*; do [ -d "$p/.git" ] && echo "pkg $(basename $p)=$(git -C $p rev-parse HEAD)"; done
  echo "files=$(find . -xdev | wc -l)"; du -sh . ; } > MANIFEST.txt
cat MANIFEST.txt
NAME="env-$ENV-$(date +%Y%m%d)"
log "archive $NAME"
tar -C "$TMPDIR" -cf - pe-env | zstd -q -T16 -6 -o "$TMPDIR/$NAME.tar.zst"
cp "$TMPDIR/$NAME.tar.zst" "$OUT/$NAME.tar.zst.part" && mv "$OUT/$NAME.tar.zst.part" "$OUT/$NAME.tar.zst"
cp MANIFEST.txt "$OUT/$NAME.MANIFEST.txt"
(cd "$OUT" && sha256sum "$NAME.tar.zst" > "$NAME.tar.zst.sha256" && cat "$NAME.tar.zst.sha256")
log done
