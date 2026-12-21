"""Offline preparation only. No solution extraction, model or scoring API."""

from collections import Counter
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import subprocess as sp
import sys
import unicodedata

sys.path.insert(0, "/app")
from features import encode, h, seal, sealed, features, finish, graph_features

PINS = {
    "mini": "5746b7d6c47855ce1294bed87329618ff7f1bc31",
    "putnam": "5fb50bbcdc24954889e571005dee91c199384360",
    "math": "0c200c9b54fe785fbaeea52be8f47c60245788bc",
}
KEY = Path("/key").read_bytes()
counts = Counter()


def git(name):
    return [
        "/usr/bin/git",
        "--no-replace-objects",
        "--git-dir=" + ("/math.git" if name == "math" else "/input/" + name + ".git"),
    ]


def roster(name):
    base = {"math": "Mathlib/", "mini": "MiniF2F/", "putnam": "lean4/src/"}[name]
    data = sp.check_output(git(name) + ["ls-tree", "-r", "-z", PINS[name], "--", base])
    paths = {}
    for line in data.split(b"\x00")[:-1]:
        meta, p = line.decode().split("\t", 1)
        if (
            not p.endswith(".lean")
            or name == "mini"
            and not p.startswith(("MiniF2F/Test/", "MiniF2F/Valid/"))
        ):
            continue
        kind, typ, obj = meta.split()
        if typ != "blob" or kind != "100644" or p in paths:
            raise ValueError("tree")
        paths[p] = obj
    if len(paths) != {"math": 8743, "mini": 488, "putnam": 672}[name]:
        raise ValueError("scope")
    if name == "math":
        approved = json.loads(Path("positive").read_bytes())
        if len(approved) != 3760:
            raise ValueError("positive")
        for p, oid, _ in approved:
            if paths.pop(p) != oid or int(hashlib.sha1(p.encode()).hexdigest(), 16) % 100 >= 90:
                raise ValueError("assignment")
    return paths


def blobs(name, paths):
    with sp.Popen(git(name) + ["cat-file", "--batch"], stdin=sp.PIPE, stdout=sp.PIPE) as g:
        for p, oid in sorted(paths.items()):
            g.stdin.write((oid + "\n").encode())
            g.stdin.flush()
            received, kind, size = g.stdout.readline().decode().split()
            raw = g.stdout.read(int(size))
            if (
                kind != "blob"
                or received != oid
                or g.stdout.read(1) != b"\n"
                or hashlib.sha1(b"blob %d\x00" % len(raw) + raw).hexdigest() != oid
            ):
                raise ValueError("object")
            yield p, raw.decode("utf-8-sig")
        g.stdin.close()
        if g.wait():
            raise ValueError("reader")


def surface(rosters):
    with open("surface", "xb") as out, sp.Popen(
        ["/build/Surface"], stdin=sp.PIPE, stdout=sp.PIPE
    ) as proc:
        for name, paths in rosters.items():
            for path, raw in blobs(name, paths):
                proc.stdin.write(encode(raw) + b"\n")
                proc.stdin.flush()
                errors, rows = json.loads(proc.stdout.readline())
                counts[name + "_files"] += 1
                counts[name + "_diagnostic_files"] += int(bool(errors))
                counts[name + "_unresolved_files"] += int(not rows)
                counts[name + "_signatures"] += len(rows)
                group = seal(KEY, h([name, path]))
                for i, t in enumerate(rows):
                    if any(not a or a == "by" for a in t):
                        raise ValueError("unsafe")
                    feat = sealed(KEY, features(t, None))
                    out.write(encode([group, i, feat["surface"]]) + b"\n")
        proc.stdin.close()
        if proc.wait():
            raise ValueError("parser")


def tree(line):
    row = json.loads(line)
    if len(row) == 3:
        return row
    name, ty = row
    ident = seal(KEY, h(unicodedata.normalize("NFC", name)))
    return encode([ident, sealed(KEY, {"type": graph_features(ty)})["type"]]) + b"\n"


def types(paths):
    modules = sorted(p[:-5].replace("/", ".") for p in paths)
    Path("modules").write_text("".join(m + "\n" for m in modules))
    with Pool(6) as pool, open("types", "xb") as out, sp.Popen(
        ["/build/Graph"], stdout=sp.PIPE
    ) as proc:
        end = None
        for row in pool.imap(tree, proc.stdout, chunksize=32):
            if end is not None:
                raise ValueError("end")
            if isinstance(row, list):
                end = row
                continue
            out.write(row)
            counts["typed"] += 1
        if proc.wait() or not end or end[0] != counts["typed"] or end[2] != len(modules):
            raise ValueError("coverage")
        counts["loaded_modules"] = end[1]
        counts["absent_modules"] = end[2] - end[1]


if __name__ == "__main__":
    if Path("/candidates").exists() or Path("/home").exists():
        raise ValueError("isolation")
    rosters = {name: roster(name) for name in PINS}
    surface(rosters)
    Path("surface_counts").write_bytes(encode(counts))
    types(rosters["math"])
    finish(
        dict(
            schema="answer-free-index/2",
            pins=PINS,
            counts=counts,
            manual_pairs=0,
            student=False,
            scoring=False,
            key_id=h(KEY.hex()),
        ),
        ["surface", "types", "modules", "positive"],
    )
