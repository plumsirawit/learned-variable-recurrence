# Source inside a job: extracts a built env archive into node-local $TMPDIR.
#   source env_extract.sh <archive.tar.zst>   -> sets PE_ENV, PATH
set -e
tar --zstd -xf "$1" -C "$TMPDIR"
export PE_ENV="$TMPDIR/pe-env" PATH="$TMPDIR/pe-env/toolchain/bin:$PATH" ELAN_HOME=/nonexistent
set +e
