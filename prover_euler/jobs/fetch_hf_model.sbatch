#!/bin/bash
# Download a pinned Hugging Face model revision into the private workspace (owner-only).
#   PE_ROOT=... sbatch --export=ALL,PE_ROOT,REPO=org/name,REV=<sha>[,KIND=datasets,INCLUDE=<regex>] fetch_hf_model.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-fetch-model
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=2g
#SBATCH --time=02:00:00
set -euo pipefail
: "${PE_ROOT:?}" "${REPO:?}" "${REV:?}"
module load eth_proxy
umask 077
KIND=${KIND:-models}; INCLUDE=${INCLUDE:-.}
D="$PE_ROOT/$KIND/$(basename "$REPO")@${REV:0:12}"; mkdir -p "$D"; cd "$D"
API="https://huggingface.co/api/$KIND/$REPO/revision/$REV"
PFX=""; [ "$KIND" = datasets ] && PFX="datasets/"
curl -fsSL -A "generic-client" "$API" -o api.json
python3 -I -c 'import json,sys; d=json.load(open("api.json")); assert d["sha"]==sys.argv[1], d["sha"]; import re; print("\n".join(s["rfilename"] for s in d["siblings"] if re.search(sys.argv[2],s["rfilename"])))' "$REV" "$INCLUDE" > files.txt
while read -r f; do
  [ -s "$f" ] && continue; mkdir -p "$(dirname "$f")"
  curl -fsSL -A "generic-client" --retry 5 -o "$f.part" "https://huggingface.co/$PFX$REPO/resolve/$REV/$f" && mv "$f.part" "$f"
done < files.txt
sha256sum $(cat files.txt) > SHA256SUMS.local
du -sh . ; wc -l < files.txt
