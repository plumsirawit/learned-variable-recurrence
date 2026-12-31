"""Audit-only exact-byte witnesses from earlier Mathlib releases. No execution or model inputs."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from .cohort3 import SOURCES
from .corpus import sha
from .credit_history import git, REV
from .f2_bpe import records
from .f2_data import formal
from .frontier import digest
from .night import OUT, active
from .origin_screen import signals
from .release_audit import assessment, write, LICENSE, DIRECT

RELEASES = "90beba11dfa9b79d7344993b71522d54a5d2faaa90a0725e9eeaa01a2ff6cc54"
CREDITS = "3e918260f78697123f1cafafb203bc9ad4f19c8ea8eb5e3b4781f9904406a401"
REGISTER = "5a9cdba0458256d9906999e52dbe6ade246d6788b082b4ac807e20bba92986b0"
ARCHIVE = OUT / "witness.git"


def history():
    active()
    if (
        sha(OUT / "snapshots.json") != RELEASES
        or sha(OUT / "credit_all/hits.json") != CREDITS
        or sha(SOURCES / "direct-parents.json") != REGISTER
    ):
        raise ValueError("index drift")
    revs = json.loads((OUT / "snapshots.json").read_bytes())
    seq = git("rev-list", "--first-parent", REV).decode().splitlines()
    pos = {k: i for i, k in enumerate(seq)}
    if len(seq) != 36762 or len(pos) != len(seq) or seq[0] != REV:
        raise ValueError("ancestry")
    floor = {}
    for h, r in json.loads((OUT / "credit_all/hits.json").read_bytes()).items():
        for p in r["files"]:
            floor[p] = max(floor.get(p, -1), pos[h])
    return revs, pos, floor


def local(root, *args, data=None):
    active()
    return subprocess.run(
        ["git", "--git-dir=" + str(root), "-c", "protocol.allow=never", *args],
        input=data,
        check=True,
        capture_output=True,
        timeout=90,
    ).stdout


def blobs(root, revision, paths):
    # No directory walk, checkout, execution or retrieval of missing objects.
    if not paths or any(
        not re.fullmatch(r"Mathlib/[A-Za-z0-9_/'\u0080-\uffff]+\.lean", p) for p in paths
    ):
        raise ValueError("scope")
    if local(root, "rev-parse", revision + "^{commit}").decode().strip() != revision:
        raise ValueError("revision")
    if local(root, "ls-tree", revision, "--", "NOTICE", "NOTICE.md", "NOTICE.txt"):
        raise ValueError("notice")
    if hashlib.sha256(local(root, "show", revision + ":LICENSE")).hexdigest() != LICENSE:
        raise ValueError("license")
    entries = local(root, "ls-tree", "-z", revision, "--", *sorted(paths))
    keys = {}
    for entry in entries.rstrip(b"\0").split(b"\0") if entries else []:
        info, p = entry.decode().split("\t")
        mode, kind, key = info.split()
        if mode != "100644" or kind != "blob" or p not in paths or p in keys:
            raise ValueError("file type")
        keys[p] = key
    buf = local(root, "cat-file", "--batch", data="".join(h + "\n" for h in keys.values()).encode())
    start = 0
    for path, oid in keys.items():
        end = buf.index(b"\n", start)
        key, kind, n = buf[start:end].decode().split()
        n = int(n)
        raw = buf[end + 1 : end + 1 + n]
        start = end + 2 + n
        if (
            key != oid
            or kind != "blob"
            or hashlib.sha1(f"blob {n}\0".encode() + raw).hexdigest() != oid
            or buf[start - 1] != 10
        ):
            raise ValueError("object drift")
        yield path, oid, raw.decode()
    if start != len(buf):
        raise ValueError("trailing data")


def span(raw, query):
    # Demand full lines, an unambiguous byte occurrence and no indented continuation.
    if not query or query[0].isspace() or not formal(query):
        return None
    pos = raw.find(query)
    if pos < 0 or raw.find(query, pos + 1) >= 0 or (pos and raw[pos - 1] != "\n"):
        return None
    tail = raw[pos + len(query) :]
    if tail and not tail.startswith("\n"):
        return None
    if tail.lstrip("\n").startswith(
        (" ", "\t", "|", "where ", "termination_by ", "decreasing_by ")
    ):
        return None
    start = len(raw[:pos].encode())
    return [start, start + len(query.encode())]


def inventory():
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    queries = defaultdict(dict)
    for k, u, x, y in records():
        if u not in parents or k not in DIRECT or k == "segment":
            continue
        r = parents[u]
        if (
            digest(x + y) != u
            or u in queries[r["path"]]
            or r["role"] != ("sft" if k == "whole" else "dense")
        ):
            raise ValueError("scope")
        queries[r["path"]][u] = (k, x + y, len(x.encode()))
    if len(queries) != 2842 or sum(map(len, queries.values())) != 54679:
        raise ValueError("population")
    return queries


def measure(root, revision, paths, queries):
    counts = Counter()
    evidence = {}
    for p, key, text in blobs(root, revision, paths):
        counts["present"] += 1
        review, reason, notice = assessment(text)
        if review != "GREEN":
            counts[reason] += 1
            continue
        if signals(text):
            counts["file_marker"] += 1
            continue
        approved = {}
        for u, (kind, t, split) in queries[p].items():
            where = span(text, t)
            if not where:
                continue
            a, b = where
            if hashlib.sha256(text.encode()[a:b]).hexdigest() != u:
                raise ValueError("byte match")
            approved[u] = [kind, a, b, split]
            counts[kind] += 1
        if approved:
            evidence[p] = dict(
                revision=revision,
                oid=key,
                source_sha256=digest(text),
                notice=notice,
                license=LICENSE,
                spans=approved,
            )
    return dict(paths=len(paths), matched=len(evidence), counts=counts), evidence


def run(label):
    if label not in {"witness_pilot", "witness_a", "witness_b"}:
        raise ValueError("label")
    revs, pos, floor = history()
    queries = inventory()
    if label == "witness_pilot":
        choices = {"2026-09": revs["2026-09"]}
    else:
        if sha(OUT / "credit_repeat/hits.json") != CREDITS or sha(
            OUT / "credit_all/receipt.json"
        ) != sha(OUT / "credit_repeat/receipt.json"):
            raise ValueError("history replication")
        choices = dict(reversed(list(revs.items())))
    dest = OUT / label
    dest.mkdir(mode=0o700)
    stats = {}
    found = {}
    for name, h in choices.items():
        paths = {p for p in floor if pos[h] > floor[p] and p not in found}
        if not paths:
            continue
        report, results = measure(ARCHIVE, h, paths, queries)
        found.update(results)
        stats[name] = report
        print(name, report, flush=True)
    obj = dict(
        code=sha(Path(__file__)),
        history=CREDITS,
        revisions=RELEASES,
        scope=REGISTER,
        counts=stats,
        files=len(found),
        keys=sum(len(r["spans"]) for r in found.values()),
        evidence=write(dest / "audit.json", found),
        status="AUDIT_ONLY",
        uses=[],
    )
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
