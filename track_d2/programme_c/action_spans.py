"""Read-only pilot of tactic syntax and declaration spans. No eligibility grant."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tarfile

from ..cpu_budget import REPORTS, require, reserve
from ..replay import LEAN
from ..custody_return import immutable
from . import chronology as c, trace_delivery as d, full_tree as f
from .limits import check, room

SOURCE = Path(__file__).with_name("ActionSpans.lean")
PIN = "337636a385f1b03e098538984fc19bed687f4279d0aa7377b73e4fffd7b7433b"


def command():
    require(f.sha(SOURCE) == PIN)
    cmd = c.command()
    i = cmd.index("/parser")
    require(cmd[i - 2] == "--ro-bind" and cmd[-1] == "/parser")
    cmd[i - 2 : i + 1] = [
        "--ro-bind",
        str(LEAN.parent.parent),
        str(LEAN.parent.parent),
        "--ro-bind",
        str(SOURCE),
        "/Spans.lean",
    ]
    return cmd[:-1] + [str(LEAN), "-j1", "--run", "/Spans.lean"]


def ask(proc, text, queries, *, commands=False):
    check()
    proc.stdin.write(json.dumps([text, queries], ensure_ascii=False).encode() + b"\n")
    proc.stdin.flush()
    response = proc.stdout.readline()
    require(response and response.startswith(b"["))
    errors, parsed, hits, *extra = json.loads(response)
    require(len(extra) == int(commands))
    require(set(parsed) <= set(range(len(queries))))
    by_index = defaultdict(list)
    for i, end, lo, hi in hits:
        require(
            i in parsed and 0 <= lo <= queries[i][0] < end <= hi <= len(text.encode())
        )
        by_index[i].append((end, lo, hi))
    return (errors, set(parsed), by_index, *extra)


def synthetic(proc):
    text = "theorem α (p : Prop) (h : p) : p := by\n  exact   h\n"
    pos = text.encode().index(b"exact")
    errors, parsed, hits = ask(
        proc,
        text,
        [[pos, "exact h"], [pos, "exact z"], [pos + 1, "exact h"], [pos, "exact"]],
    )
    require(
        not errors
        and 0 in parsed
        and dict(hits) == {0: [(len(text.encode()) - 1, 0, len(text.encode()) - 1)]}
    )


def audit(proc, doc, text, stats, bindings=None, *, collect=None):
    lines = text.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    queries, groups = [], []
    indices = []
    for ordinal, row in enumerate(doc["tactics"]):
        a = row["tactic"]
        if not a.strip() or len(a) > 192 or not row["goals"].strip():
            continue
        i, col = row["line"] - 1, row["col"]
        if not (0 <= i < len(lines) and 0 <= col < len(lines[i])):
            stats["outside"]["rows"] += 1
            continue
        at = starts[i] + col
        off = len(text[:at].encode())
        group = "other"
        if text.startswith(a, at):
            group = "literal"
        elif " ".join(text[at : at + len(a) + 128].split()).startswith(
            " ".join(a.split())
        ):
            group = "space"
        indices.append(ordinal)
        queries.append((off, a))
        clean = f.clean(a)
        if (
            group == "literal"
            and clean
            and f.formal(clean.strip())
            and f.goal(row["goals"])
        ):
            group = "preliminary"
        groups.append(group)
    if collect is not None:
        return collect(queries, indices, groups)
    if not queries:
        return 0
    errors, parsed, hits = ask(proc, text, queries)
    raw = text.encode()
    for i, (off, a) in enumerate(queries):
        count = stats[groups[i]]
        count["rows"] += 1
        if i not in parsed:
            count["label_parse_hold"] += 1
        elif not hits[i]:
            count["no_tree_match"] += 1
        elif len(hits[i]) != 1:
            count["ambiguous"] += 1
        else:
            end, _, _ = hits[i][0]
            if bindings is not None:
                bindings.append(
                    [
                        indices[i],
                        groups[i],
                        off,
                        *hits[i][0],
                        errors,
                        raw[off:end] == a.encode(),
                    ]
                )
            count["unique_match"] += 1
            if end > off + len(a.encode()):
                count["longer_span"] += 1
            elif end < off + len(a.encode()):
                count["shorter_span"] += 1
            count["full_in_clean_file"] += int(
                not errors and raw[off:end] == a.encode()
            )
            count["literal_full_span"] += int(raw[off:end] == a.encode())
            count["unique_in_clean_file"] += int(not errors)
    return int(errors > 0)


def run(n):
    room(32 << 20)
    tree = d.inventory()
    data, sums = d.archive()
    expected = {k: h for h, k in (s.split("  ", 1) for s in sums.decode().splitlines())}
    paths = sorted(tree, key=lambda p: sha256(("pc-span-v1/" + p).encode()).digest())[
        :n
    ]
    counters = defaultdict(Counter)
    skipped = errors = 0
    with sp.Popen(command(), stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            synthetic(proc)
            print("controls passed", flush=True)
            for path in paths:
                check()
                name = "traces/" + path.replace("/", "__") + ".json.gz"
                blob = tar.extractfile(name).read()
                require(sha256(blob).hexdigest() == expected[name])
                doc = json.loads(gzip.decompress(blob))
                require(doc["file"] == path)
                if doc["errors"]:
                    skipped += 1
                    continue
                oid, h, _ = tree[path]
                raw = f.git(f.SOURCE, "cat-file", "blob", oid)
                require(sha256(raw).hexdigest() == h)
                errors += audit(proc, doc, raw.decode(), counters)
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    check()
    return dict(
        parser=PIN,
        implementation=f.sha(Path(__file__)),
        tree=d.SOURCE,
        archive=d.ARCHIVE,
        modules=n,
        trace_error_files=skipped,
        files_with_parser_errors=errors,
        counts=counters,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    label, size = sys.argv[1:]
    require(label.isdigit() and int(size) in (8, 256))
    target = REPORTS / "programme_c" / ("action_spans" + label + ".json")
    require(not target.exists())
    with reserve("pc_spanpilot", 155, 2):
        check(155)
        doc = run(int(size))
        immutable(target, (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode())
        print(doc["counts"])
