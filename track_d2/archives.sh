#!/bin/bash
set -euo pipefail
umask 077
base=$(realpath "$(dirname "$0")")
mkdir -p "$1"
cd "$1"
for lock in upstream mathcode; do
    while read -r repo rev digest archive; do
        if [[ ! -e "$archive" ]]; then
            tmp=$(mktemp .partial.XXXXXXXX)
            curl --speed-time 60 --speed-limit 1024 --max-time 300 --retry 2 -fsSL \
                "https://codeload.github.com/$repo/tar.gz/$rev" -o "$tmp"
            echo "$digest  $tmp" | sha256sum -c -
            mv -n "$tmp" "$archive"
        fi
        echo "$digest  $archive" | sha256sum -c -
    done < "$base/$lock.lock"
done
