#!/bin/bash
# Read only the pinned arXiv collection, never evaluate fetched text.
set -euo pipefail
umask 077
index=$(realpath "$(dirname "$0")/papers.sha256")
mkdir -p "$1"
cd "$1"
rev=963fe980c55b353980653f1a27c1dc0c8a2d7058
while read -r digest part; do
    if [[ ! -e $part ]]; then
        tmp=$(mktemp .partial.XXXXXXXX)
        curl --speed-time 60 --speed-limit 1024 --max-time 300 --retry 2 -fsSL \
          "https://huggingface.co/datasets/common-pile/arxiv_papers/resolve/$rev/$part" -o "$tmp"
        echo "$digest  $tmp" | sha256sum -c -
        mv -n "$tmp" "$part"
    fi
    echo "$digest  $part" | sha256sum -c -
done < "$index"
