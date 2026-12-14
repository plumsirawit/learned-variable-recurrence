#!/bin/bash
# Reproducible Lean 4 + Mathlib + REPL setup for LVR-Prover v1 (all in /tmp/lvr-spongn; home has no space).
# Installed 2026-12-14: elan, toolchain leanprover/lean4:v4.37.0-rc2 (= Mathlib master + repl master pin),
# Lake project /tmp/lvr-spongn/lean/prover (requires mathlib rev v4.37.0-rc2, prebuilt cache), repl at 7cd717a.
set -e
export ELAN_HOME=/tmp/lvr-spongn/elan PATH=/tmp/lvr-spongn/elan/bin:$PATH
export XDG_CACHE_HOME=/tmp/lvr-spongn/cache MATHLIB_CACHE_DIR=/tmp/lvr-spongn/cache/mathlib
TC=leanprover/lean4:v4.37.0-rc2
mkdir -p /tmp/lvr-spongn/lean $XDG_CACHE_HOME
cd /tmp/lvr-spongn/lean
[ -x $ELAN_HOME/bin/elan ] || { curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -o elan-init.sh
                                sh elan-init.sh -y --no-modify-path --default-toolchain none; }
elan toolchain install $TC && elan default $TC
[ -d prover ] || lake new prover math          # fetches Mathlib + its prebuilt .olean cache
[ -d repl ] || { git clone -q https://github.com/leanprover-community/repl.git && (cd repl && git checkout -q 7cd717a); }
(cd repl && lake build)
echo "ok: run the REPL with: cd /tmp/lvr-spongn/lean/prover && lake env /tmp/lvr-spongn/lean/repl/.lake/build/bin/repl"
