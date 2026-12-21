"""Read-only verification of frozen v7 and its receipts within the D2 reservation."""

import json
from pathlib import Path
from .corpus import sha
from .custody_run import OUT, ROOT, Z, active, private
from .release import stamp

BASE = OUT / "screened_a"
COPY = OUT / "screened_b"


def guard():
    # Reservation, host, STOP, revocation and disk reserve. The older worker
    # gates remain unchanged. This path has no generation or training entry.
    active()
    private(OUT)
    for folder in (ROOT, OUT, BASE, COPY, OUT / "screening2", Z, ROOT.parent / "lvr-track-e"):
        if any((folder / name).exists() for name in ("STOP", "REVOKED")):
            raise RuntimeError("frozen corpus stopped")


def pair(folder):
    guard()
    if folder != BASE:
        raise ValueError("only frozen v7")

    def tree(root):
        files = {}
        for path in private(root).rglob("*"):
            if path.is_symlink():
                raise ValueError("unexpected link")
            if path.is_file():
                files[str(path.relative_to(root))] = sha(path)
        return files

    first = tree(BASE)
    if not first or first != tree(COPY):
        raise ValueError("replication")
    guard()
    return stamp(first)


def extra_chains(expected):
    """Check the existing trace pair against its original writer, without invoking it."""
    from . import current_actions as writer

    guard()
    for folder in (OUT / "syntax_trace_c", OUT / "syntax_trace_d"):
        receipt = private(folder) / "receipt.json"
        if (
            any((folder / flag).exists() for flag in ("STOP", "REVOKED"))
            or sha(receipt) != expected
        ):
            raise ValueError("frozen trace pair")
        meta = json.loads(receipt.read_bytes())
        path = folder / "chains.jsonl"
        if (
            sha(path) != meta["rows"]
            or meta["code"] != sha(Path(writer.__file__))
            or meta["manifest"] != writer.CURRENT
            or meta["probe"] != writer.transitions.BUILD
        ):
            raise ValueError("frozen trace ancestry")
    with path.open("rb") as f:
        rows = {c["parent"]: c for row in map(json.loads, f) for c in row["chains"]}
    if len(rows) != meta["counts"]["chain"]:
        raise ValueError("frozen trace count")
    guard()
    return rows
