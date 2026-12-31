"""Read-only evidence for Euler's fixed ordinary draw. No executable payloads."""

from hashlib import file_digest, sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import tarfile

from .. import replay
from . import module_draw as m, module_range
from .span_census import WORK, check, d, digest, encode, f, private, require


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected)
    return json.loads(raw)


def bindings():
    out = m.b.OUT
    prior = pinned(out / "module_readback1.json", module_range.PRIOR)
    frame = pinned(out / "sequence_spans1.json", m.b.pilot.c.FRAME)
    sample = json.loads(
        private(WORK / ("sequences-" + frame["engine"]) / "selection").read_bytes()
    )
    require(digest(sample) == frame["selection"] and not frame["uses"])
    excluded = {(b, t) for group in sample.values() for _, b, t, _ in group}
    data, sums = d.archive()
    files = {n: h for h, n in (s.split("  ", 1) for s in sums.decode().splitlines())}
    tree = {}
    for path, (oid, blob, _) in d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        tree[blob, files[member]] = path, member, oid
    require(len(tree) == 8743 and len(excluded) == 191)
    selected = []
    for lane, receipt in enumerate(prior["receipts"]):
        doc = pinned(out / f"module_draw{lane}_1.json", receipt)
        keys = m.select(set(tree), excluded, lane)
        require(digest(keys) == doc["selected"] and doc["lane"] == lane)
        selected.extend(keys)
    needed = set(selected)
    require(len(needed) == len(selected) == 200)
    ref = pinned(out / "parent_spans1.json", m.seq.d.PARENT)
    require(frame["parent"] == m.seq.d.PARENT and ref["finished"] and not ref["uses"])
    root = private(WORK / ("parents-" + ref["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == ref["commitment"])
    rows = {}
    for h in hashes:
        check()
        block = json.loads(private(root / h).read_bytes())
        require(
            digest(block) == h
            and block["engine"] == ref["engine"]
            and not block["uses"]
        )
        for blob, trace, actions in block["rows"]:
            if (blob, trace) in needed:
                require((blob, trace) not in rows)
                rows[blob, trace] = actions
    result = []
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for key in selected:
            check()
            path, member, oid = tree[key]
            packed = tar.extractfile(member).read()
            require(sha256(packed).hexdigest() == key[1])
            trace = json.loads(gzip.decompress(packed))
            require(trace["file"] == path)
            actions = rows.get(key, [])
            if actions:
                raw = f.git(f.SOURCE, "cat-file", "blob", oid)
                require(not trace["errors"] and sha256(raw).hexdigest() == key[0])
                for binding in actions:
                    require(all(type(x) is int and x >= 0 for x in binding))
                    i, l, u, n, v, end, o, e = binding
                    require(l <= n < v and v + 2 <= o < e <= end <= u <= len(raw))
                    action = trace["tactics"][i]
                    require(action["tactic"].encode() == raw[o:e])
                    require(action["decl_line"] == 1 + raw.count(b"\n", 0, n))
            result.append([key, actions])
    require(sum(bool(a) for _, a in result) == 142)
    return result


def libraries():
    """Inventory the public compiled library trees, excluding the Lean sysroot."""
    check()
    dependencies = replay.runtime()
    paths = [Path(p) for p in replay.LIBS.split(":")]
    require(paths.pop() == replay.LEAN.parent.parent / "lib/lean")
    root = f.SOURCE
    suffixes = (".olean", ".olean.private", ".olean.server", ".ir", ".ir.sig")
    rows, search = [], []
    for lib in paths:
        check()
        relative = lib.relative_to(root).as_posix()
        require(
            lib.resolve() == lib and lib.parts[-4:] == (".lake", "build", "lib", "lean")
        )
        search.append([relative, lib.is_dir()])
        if not lib.is_dir():
            require(relative == ".lake/packages/Cli/.lake/build/lib/lean")
            continue
        for j, file in enumerate(sorted(lib.rglob("*"))):
            if j % 128 == 0:
                check()
            require(not file.is_symlink())
            if not file.name.endswith(suffixes):
                continue
            name = file.relative_to(root).as_posix()
            require(file.is_file() and file.resolve() == file)
            before = file.stat()
            with file.open("rb") as stream:
                h = file_digest(stream, "sha256").hexdigest()
            after = file.stat()
            require(
                (before.st_ino, before.st_size, before.st_mtime_ns)
                == (after.st_ino, after.st_size, after.st_mtime_ns)
            )
            rows.append([name, before.st_size, h])
    require(any(n == ".lake/build/lib/lean/Mathlib.olean" for n, _, _ in rows))
    return dict(
        search=search,
        files=rows,
        packages=dependencies,
        mathlib=f.BASE,
        lock=f.sha(root / "lake-manifest.json"),
        lean=f.sha(replay.LEAN),
    )


def readback():
    check()
    result = bindings()
    libs = libraries()
    check()
    data = dict(
        schema="ordinary-parent-bindings/v1",
        uses=[],
        training=False,
        release=False,
        grants=0,
        readback=module_range.PRIOR,
        parent=m.seq.d.PARENT,
        modules=result,
    )
    return {"parents.json": encode(data), "inventory.json": encode(libs)}, dict(
        purpose="offline-draw-reference-only",
        modules=len(result),
        grants=0,
        actions=sum(len(a) for _, a in result),
        parents=sum(len({(r[1], r[2]) for r in a}) for _, a in result),
        files=len(libs["files"]),
        bytes=sum(x[1] for x in libs["files"]),
        olean=sum(x[0].endswith(".olean") for x in libs["files"]),
        packages=libs["packages"],
    )


def compare(reference, parents):
    """Confirm ordered action bindings against the earlier handoff, without Lean."""
    require(reference["readback"] == parents["readback"] == module_range.PRIOR)
    require(parents["parent"] == m.seq.d.PARENT)
    require(not parents["uses"] and not parents["training"] and not parents["grants"])
    rows = [row for draw in reference["draws"] for row in draw]
    require(len(rows) == len(parents["modules"]) == 200)
    blocks = actions = 0
    for row, (key, bindings) in zip(rows, parents["modules"], strict=True):
        require(row["key"] == key)
        if "skip" in row:
            require(bool(bindings) == (row["skip"] == "no_simple_block"))
            continue
        groups = {}
        for i, l, u, n, v, end, o, e in bindings:
            groups.setdefault((v, end), []).append([o, e])
        hit = set()
        for _, steps in row["blocks"]:
            spans = [[a, z] for a, z, _, _ in steps]
            matches = [k for k, group in groups.items() if sorted(group) == spans]
            require(len(matches) == 1 and matches[0] not in hit)
            hit.add(matches[0])
            blocks += 1
            actions += len(steps)
        require(max(end for v, end in hit) == row["prefix_bytes"])
    require((blocks, actions) == (768, 1214))
    return blocks, actions
