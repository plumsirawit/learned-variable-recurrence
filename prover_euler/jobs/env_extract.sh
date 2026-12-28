# Source inside a job: extract a built archive into node-local $TMPDIR/<name>/.
#   source env_extract.sh <archive.tar.zst> <name>   -> echoes the extracted root
pe_extract(){ mkdir -p "$TMPDIR/$2" && tar --zstd -xf "$1" -C "$TMPDIR/$2" && echo "$TMPDIR/$2"; }
