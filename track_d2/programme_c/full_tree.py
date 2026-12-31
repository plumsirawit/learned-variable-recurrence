"""Programme C v2 private source manifest. Trace availability is not eligibility."""

from collections import Counter
from hashlib import sha256
import gzip
import json
import os
import subprocess as sp
import sys

from ..allowlist import MANIFEST as TRACE_PIN
from ..corpus import sha
from ..cpu_budget import require, reserve
from ..frontier import inputs, MANIFEST, ROOT
from ..f2_data import formal, goal
from ..f2_scan import clean
from ..custody_return import immutable
from .limits import WORK, check, room
from .sampler import measure

BASE = "0c200c9b54fe785fbaeea52be8f47c60245788bc"
TIP = "e5333192b6c8110bea3536856946caecd04f2065"
HISTORY = WORK / "chronology-v2.git"
SOURCE = ROOT / "ready/runtime"


def git(repo, *args):
    return sp.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), *args], timeout=30
    )


def modules(repo, rev):
    result = {}
    for record in git(repo, "ls-tree", "-rz", rev, "--", "Mathlib/").split(b"\0")[:-1]:
        meta, path = record.decode().split("\t", 1)
        if path.endswith(".lean"):
            mode, kind, oid = meta.split()
            require(mode == "100644" and kind == "blob" and path not in result)
            result[path] = oid
    return result


def chronology(tree):
    require(modules(HISTORY, BASE) == tree)
    commits = (
        git(HISTORY, "rev-list", "--first-parent", "--reverse", BASE + ".." + TIP)
        .decode()
        .split()
    )
    require(
        commits and git(HISTORY, "rev-parse", commits[0] + "^").decode().strip() == BASE
    )
    out = {}
    for key, paths in [
        ("same_lock", ["lean-toolchain", "lake-manifest.json"]),
        ("same_lean", ["lean-toolchain"]),
        ("observed", []),
    ]:
        changes = (
            git(
                HISTORY,
                "rev-list",
                "--first-parent",
                "--reverse",
                BASE + ".." + TIP,
                "--",
                *paths
            )
            .decode()
            .split()
            if paths
            else []
        )
        rev = (
            git(HISTORY, "rev-parse", changes[0] + "^").decode().strip()
            if changes
            else TIP
        )
        for path in paths:
            require(
                git(HISTORY, "rev-parse", BASE + ":" + path)
                == git(HISTORY, "rev-parse", rev + ":" + path)
            )
        later = modules(HISTORY, rev)
        out[key] = dict(
            revision=rev,
            commits=commits.index(rev) + 1 if rev != BASE else 0,
            total=len(later),
            added=len(later.keys() - tree.keys()),
            removed=len(tree.keys() - later.keys()),
            modified=sum(tree[p] != later[p] for p in later.keys() & tree.keys()),
        )
    return out


def trace_file(doc, text, totals, pairs, parents):
    path = doc["file"]
    lines = text.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    if doc["errors"]:
        totals["trace_errors"] += 1
        return
    for row in doc["tactics"]:
        require(row["file"] == path)
        totals["steps"] += 1
        g, a = row["goals"], row["tactic"]
        if len(a) > 192 or not a.strip() or not g.strip():
            continue
        totals["length_ok"] += 1
        line, col = row["line"] - 1, row["col"]
        if not (
            0 <= line < len(lines)
            and 0 <= col < len(lines[line])
            and text.startswith(a, starts[line] + col)
        ):
            totals["position_hold"] += 1
            continue
        t = clean(a)
        if not t or not formal(t.strip()) or not goal(g):
            totals["lexical_hold"] += 1
            continue
        totals["comments_changed"] += int(t != a)
        pairs.append((g, t.strip()))
        parents.add((path, row["decl_line"], row["decl"]))


def run(dest):
    check()
    room(256 << 20)
    tree = modules(SOURCE, BASE)
    available = {p: (oid, tr) for p, oid, tr in inputs(MANIFEST)}
    require(
        len(tree) == 8743 and len(available) == 3760 and available.keys() <= tree.keys()
    )
    require(all(oid == tree[p] for p, (oid, _) in available.items()))
    license_raw = git(SOURCE, "show", BASE + ":LICENSE")
    require(b"Apache License" in license_raw)
    counts, pairs, parents, files = Counter(), [], set(), []
    with sp.Popen(
        ["git", "--no-replace-objects", "-C", str(SOURCE), "cat-file", "--batch"],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
    ) as reader:
        try:
            for i, (path, oid) in enumerate(sorted(tree.items())):
                if i % 32 == 0:
                    check()
                reader.stdin.write((oid + "\n").encode())
                reader.stdin.flush()
                received, kind, size = reader.stdout.readline().decode().split()
                require(received == oid and kind == "blob" and 0 < int(size) < 32 << 20)
                raw = reader.stdout.read(int(size))
                require(len(raw) == int(size) and reader.stdout.read(1) == b"\n")
                counts["source_bytes"] += len(raw)
                trace = None
                if path in available:
                    trace = available[path][1]
                    file = ROOT / "traces" / (path.replace("/", "__") + ".json.gz")
                    require(sha(file) == trace)
                    doc = json.loads(gzip.decompress(file.read_bytes()))
                    require(doc["file"] == path)
                    trace_file(doc, raw.decode(), counts, pairs, parents)
                files.append([path, oid, sha256(raw).hexdigest(), trace])
        finally:
            reader.stdin.close()
        require(reader.wait() == 0)
    require(
        counts["length_ok"]
        == len(pairs) + counts["position_hold"] + counts["lexical_hold"]
    )
    check()
    scope = dict(
        schema="programme-c/source-inventory/2",
        mathlib=BASE,
        trace_source=TRACE_PIN,
        license_sha256=sha256(license_raw).hexdigest(),
        files=files,
        row_schema=["module", "blob", "source_sha256", "local_trace_sha256_or_null"],
        action_grants=[],
        uses=[],
        training_authorization=False,
    )
    immutable(
        dest / "sources.json",
        (json.dumps(scope, sort_keys=True, separators=(",", ":")) + "\n").encode(),
    )
    result = dict(
        source_manifest=sha(dest / "sources.json"),
        mathlib=BASE,
        files=len(tree),
        local_traces=len(available),
        missing_traces=len(tree) - len(available),
        counts=counts,
        preliminary_pairs=len(pairs),
        distinct_pairs=len(set(pairs)),
        distinct_goals=len(set(g for g, t in pairs)),
        distinct_tactics=len(set(t for g, t in pairs)),
        declaration_locators=len(parents),
        payload_bytes=sum(len((g + t).encode()) for g, t in pairs),
        untruncated_chars=sum(len(g + t) for g, t in pairs),
        goals_over_1200=sum(len(g) > 1200 for g, t in pairs),
        pilot_order=measure(pairs),
        chronology=chronology(tree),
        admitted=0,
        uses=[],
    )
    check()
    immutable(
        dest / "inventory.json",
        (json.dumps(result, indent=2, sort_keys=True) + "\n").encode(),
    )
    print(sha(dest / "inventory.json"))


if __name__ == "__main__":
    os.umask(0o077)
    (label,) = sys.argv[1:]
    require(label.isdigit())
    with reserve("pc_fulltree" + label, 250, 2):
        check(250)
        dest = WORK / ("tree-v2-" + label)
        dest.mkdir(mode=0o700)
        run(dest)
