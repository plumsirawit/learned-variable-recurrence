#!/bin/bash
# Run from the pilot branch root. Export to a fresh private directory only.
set -euo pipefail
umask 077
dest=${1:?supply a new absolute output directory}
[[ "$dest" = /* ]]
mkdir "$dest"
base=6b92524b3d67f6e2bf59b014f2f100f647cd6f192aca8a8b60a985ad508f13e3
git archive "$base" scripts lvr | tar -x -C "$dest"
git -C "$dest" apply "$PWD/ribeiro_r1/pilot1.patch"
cp ribeiro_r1/r1_metrics.py "$dest/scripts/"
cd "$dest/scripts"
sha256sum --check - <<'DIGESTS'
1c23cf4696c18c32954badb88ef3110996fde3933e6befe2a2b2521315e65018  train_tacgen.py
564abe77b26f90a4ff4274cee92c80e164461687009554aae841e16ce28cc65c  kv_decode.py
f20b513987cf2d80e91764a03e93f025e15b559e5fb9532e98605c22f0111cb9  lp_train.py
abb4f9eeb2abedf12f308ca06a92a3ad5b72f773c441f403184a990a7285d86a  m4_search.py
DIGESTS
