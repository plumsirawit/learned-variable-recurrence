#!/bin/bash
# Offline restoration of a selection from the closed D0/D1 archive.
# No model loading, environment activation, network transfers or job submission.
set -euo pipefail
umask 077
export LC_ALL=C
if (( $# < 2 )); then
  echo 'Usage: bash restore.sh DOWNLOADED_PARTS PRIVATE_LOCAL_PARENT [PART ...]' >&2
  exit 2
fi
src=$(realpath -e -- "$1")
parent=$(realpath -e -- "$2")
shift 2
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
index=$here/ciphertext.sha256
key=${LVR_ARCHIVE_KEY:-"$HOME/.lvr-d01-15d592d/archive.key"}
key=$(realpath -e -- "$key")
[[ -f "$index" && -d "$src" && -d "$parent" && -w "$parent" ]]
[[ -f "$key" && "$(stat -c '%u:%a:%s' "$key")" == "$(id -u):600:65" ]] || {
  echo 'Expected the private 65-byte recovery key with mode 0600.' >&2
  exit 2
}
case "$parent/" in
  "$HOME/"*|/tmp/lvr-spongn/track-d/*)
    echo 'Choose dedicated local storage outside home and the original run.' >&2
    exit 2 ;;
esac
[[ "$(stat -c %d "$parent")" != "$(stat -c %d "$HOME")" ]] || {
  echo 'Refusing to restore onto the shared home filesystem.' >&2
  exit 2
}
declare -A seen
parts=(meta accounting "$@")
for part in "${parts[@]}"; do
  [[ "$part" =~ ^[a-z0-9-]+$ && -z "${seen[$part]:-}" ]] || exit 2
  seen[$part]=1
  name=$part.tar.zst.gpg
  [[ -f "$src/$name" && ! -L "$src/$name" ]] || { echo "Missing $name" >&2; exit 2; }
  expected=$(awk -v file="$name" '$2==file {print $1}' "$index")
  [[ "$expected" =~ ^[a-f0-9]{64}$ ]] || { echo "No unique pinned digest for $name" >&2; exit 2; }
  (cd "$src" && printf '%s  %s\n' "$expected" "$name" | sha256sum -c -)
done
check_space() {
  local bytes inodes
  bytes=$(df -B1 --output=avail "$parent" | tail -1)
  inodes=$(df --output=iavail "$parent" | tail -1)
  [[ "$bytes" =~ ^[[:space:]]*[0-9]+$ && "$inodes" =~ ^[[:space:]]*[0-9]+$ ]] || exit 2
  if (( bytes < $1 + 10737418240 || inodes < $2 + 20000 )); then
    echo 'Insufficient free space or inodes including extraction headroom.' >&2
    exit 2
  fi
}
check_space 536870912 200
dest=$(mktemp -d "$parent/d01-15d592d.XXXXXXXX")
printf 'Private restore directory %s\n' "$dest"
export GNUPGHOME="$dest/gnupg"
mkdir -m 700 "$GNUPGHOME" "$dest/artifacts"
unpack() {
  gpg --no-options --batch --pinentry-mode loopback --no-symkey-cache \
      --passphrase-file "$key" --decrypt "$src/$1.tar.zst.gpg" |
    zstd -qdc | tar --extract --file=- --directory="$2" --no-same-owner \
      --no-same-permissions --keep-old-files
}
unpack meta "$dest"
unpack accounting "$dest"
(cd "$dest" && sha256sum -c accounting/CHECKSUMS && cmp meta/reconciliation.json accounting/reconciliation.json)
cp "$dest/meta/STOP" "$dest/STOP"
for part in "$@"; do
  read -r files bytes < <(awk -v part="$part" '$1==part {print $2,$3}' "$dest/meta/parts.tsv")
  check_space "$bytes" "$files"
  unpack "$part" "$dest/artifacts"
  (cd "$dest/artifacts" && sha256sum --quiet -c "$dest/meta/$part.sha256")
  printf '%s verified (%s files)\n' "$part" "$files"
done
if [[ ! -f "$dest/artifacts/STOP" ]]; then cp "$dest/STOP" "$dest/artifacts/STOP"; fi
cmp "$dest/STOP" "$dest/artifacts/STOP"
printf '%s\n' "${parts[@]}" > "$dest/RESTORED"
printf 'Verified restoration only. D0/D1 remain stopped.\n'
