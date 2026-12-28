#!/bin/bash
# Verify the pinned HF downloads: dataset against its SHA256SUMS, model LFS files against HF blob sha256.
set -u
module load eth_proxy
cd "$PE_ROOT/datasets/LVR-FormalMath-v0.4@462fc86c91cb" && grep -E ' (pairs/|[^/]+$)' SHA256SUMS | sha256sum -c --quiet && echo DATASET_OK $(grep -cE ' (pairs/|[^/]+$)' SHA256SUMS)
cd "$PE_ROOT"/models/BFS-Prover-V2-7B@533d59fc6b5e || exit 1
curl -fsS -A generic-client "https://huggingface.co/api/models/ByteDance-Seed/BFS-Prover-V2-7B/revision/533d59fc6b5e04ae6e2c25f1d88cf921061169d0?blobs=true" \
 | python3 -I -c 'import json,sys
d=json.load(sys.stdin); n=0
for s in d["siblings"]:
    if s.get("lfs"): print(s["lfs"]["sha256"]+"  "+s["rfilename"]); n+=1' > SHA256SUMS.hf
sha256sum -c --quiet SHA256SUMS.hf && echo MODEL_LFS_OK $(wc -l < SHA256SUMS.hf)
