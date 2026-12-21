"""Local-only attribution screen for pinned positive source paths. No blobs, extraction or fit."""

from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
from .cohort3 import SOURCES, binding
from .corpus import sha
from .frontier import digest
from .night import OUT, active
from .origin_screen import signals
from .release_audit import REV, write

STORE = OUT / "mathlib-metadata.git"


def git(*args, data=None):
    active()
    return subprocess.run(
        [
            "git",
            "--git-dir=" + str(STORE),
            "-c",
            "protocol.allow=never",
            "-c",
            "core.quotePath=false",
            *args,
        ],
        check=True,
        input=data,
        stdout=subprocess.PIPE,
        timeout=1600,
    ).stdout


def changes(log, allowed, skip):
    if not log.startswith(b":"):
        raise ValueError("format")
    result = {}
    for entry in log[1:].split(b"\0:"):
        h, files = entry.decode().split("\0\n", 1)
        if h in skip:
            continue
        paths = files.rstrip("\0").split("\0")
        if (
            not re.fullmatch("[0-9a-f]{40}", h)
            or h in result
            or not set(paths) <= allowed
            or len(paths) != len(set(paths))
        ):
            raise ValueError("unexpected membership")
        result[h] = paths
    return result


def scan(label):
    if label not in {"credit_pilot", "credit_all", "credit_repeat"}:
        raise ValueError("phase")
    active()
    if (
        sha(SOURCES / "direct-parents.json")
        != "5a9cdba0458256d9906999e52dbe6ade246d6788b082b4ac807e20bba92986b0"
    ):
        raise ValueError("historical attribution register")
    allowed = {
        r["path"]: r["oid"]
        for r in json.loads((SOURCES / "direct-parents.json").read_bytes()).values()
    }
    if len(allowed) != 2842 or git("rev-parse", "FETCH_HEAD").decode().strip() != REV:
        raise ValueError("revision")
    objects = Counter(
        git("cat-file", "--batch-all-objects", "--batch-check=%(objecttype)").decode().splitlines()
    )
    if set(objects) != {"tree", "commit"}:
        raise ValueError("nonmetadata")
    recent = label == "credit_pilot"
    if not recent and git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("incomplete scope")
    shallow = (STORE / "shallow").read_text().splitlines() if (STORE / "shallow").exists() else []
    path = OUT / label
    path.mkdir(mode=0o700)
    log = git(
        "log",
        "--first-parent",
        "--no-renames",
        "--no-show-signature",
        "--format=:%H",
        "--name-only",
        "-z",
        REV,
        "--",
        *sorted(allowed)
    )
    mapping = changes(log, set(allowed), set(shallow))
    byte_log = git("cat-file", "--batch", data="".join(h + "\n" for h in mapping).encode())
    edits = Counter()
    matches = {}
    labels = Counter()
    start = 0
    for h, files in mapping.items():
        stop = byte_log.index(b"\n", start)
        key, kind, n = byte_log[start:stop].decode().split()
        if key != h or kind != "commit":
            raise ValueError("metadata substitution")
        raw = byte_log[stop + 1 : stop + 1 + int(n)]
        start = stop + int(n) + 2
        if byte_log[start - 1 : start] != b"\n":
            raise ValueError("bad length")
        meta, body = raw.decode("utf8", "replace").split("\n\n", 1)
        author = next(line for line in meta.splitlines() if line.startswith("author "))
        text = author + "\n" + body
        hits = signals(text)
        edits.update(files)
        if hits:
            matches[h] = dict(files=files, hits=hits, message=digest(text))
            labels.update(t for _, t, _ in hits)
    if start != len(byte_log):
        raise ValueError("extra metadata")
    flagged = {p for m in matches.values() for p in m["files"]}
    obj = dict(
        **binding(),
        code=sha(Path(__file__)),
        signals=sha(Path(__file__).with_name("origin_screen.py")),
        revision=REV,
        first_parent=int(git("rev-list", "--count", "--first-parent", REV)),
        shallow=bool(shallow),
        objects=objects,
        commits=len(mapping),
        edits=sum(edits.values()),
        paths=len(edits),
        hits=len(matches),
        flagged=len(flagged),
        labels=labels,
        mapping=write(path / "paths.json", mapping),
        evidence=write(path / "hits.json", matches),
        uses=[]
    )
    write(path / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    scan(sys.argv[1])
