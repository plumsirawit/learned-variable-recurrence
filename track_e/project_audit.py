"""Independently compare complete or partial native builds to the five producer inventories."""

from collections import Counter
import json
import re
from pathlib import Path
from . import project_build as b, project_sources as src, transport as t
from .digest_offer import check, pin, encode


def targets(records):
    wanted = {}
    for v in records:
        for name, h in v["library_files"].items():
            if name.startswith(src.PREFIX):
                check(wanted.setdefault(name[len(src.PREFIX) :], h) == h)
    return wanted


def additional_imports(text, project):
    # Account for imports broken across lines. The isolated compiler and
    # comparisons against the original output hashes remain mandatory.
    names = re.findall(
        r"(?m)^[ \t]*(?:(?:public|meta|private)\s+)*import\s+(?:all\s+)?([\w.]+)", text
    )
    return {x.replace(".", "/") + ".lean" for x in names if x.startswith(project + ".")}


def audit(private, guard, project, lane):
    check(lane in ("a", "b"))
    records, expected, _ = src.scope(private, guard, project)
    origin, idx, modules, deps = b.plan(private, guard, project)
    check(modules == expected)
    wanted = targets(records)
    token = pin(
        encode(
            [
                pin(Path(f).read_bytes())
                for f in (b.__file__, src.__file__, b.eb.__file__, b.rr.__file__)
            ]
            + [
                b.eb.ea.RUNTIME,
                b.eb.cache.LIBRARY,
                b.INDEX[project],
                pin(encode(expected)),
                lane,
            ]
        )
    )
    root = t.private(private / ("original-" + token))
    lib = t.private(root / "library")
    verified = {}
    files = {}
    differences = Counter()
    affected = set()
    for path in deps:
        guard()
        name = pin(encode(path)) + ".json"
        if not (root / name).exists():
            continue
        entry = json.loads(t.read(root, name))
        target = Path(path).with_suffix(".olean")
        check(entry["source"] == idx[path] and entry["files"][target.name] == expected[path])
        check(entry["files"].keys() == b.artifacts(target))
        for key, h in entry["files"].items():
            rel = str(target.parent / key)
            check(pin(t.read(lib / target.parent, key)) == h)
            files[rel] = h
            if h != wanted[rel]:
                differences[key.split(".", 1)[1]] += 1
                affected.add(path)
        verified[path] = entry
    check(verified and all(set(deps[path]) <= verified.keys() for path in verified))
    check(
        {
            str(f.relative_to(lib))
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
        == files.keys()
    )
    fingerprint = pin(encode(verified))
    if len(verified) == len(deps):
        check(pin(t.read(root, "inventory.json")) == fingerprint)
        failures = {}
    else:
        candidates = []
        for file in root.glob("partial-*.json"):
            data = t.read(root, file.name)
            check(file.name == "partial-" + pin(data) + ".json")
            receipt = json.loads(data)
            if receipt["verified"] == fingerprint:
                candidates.append(receipt["failed"])
        (failures,) = candidates
        check(set(deps) - verified.keys() == failures.keys())
    print(
        project,
        len(verified),
        len(files),
        dict(differences),
        dict(Counter(failures.values())),
        fingerprint,
        flush=True,
    )
    graph = {}
    for path in verified.keys() - affected:
        guard()
        raw = t.read(origin, idx[path])
        check(pin(raw) == idx[path])
        graph[path] = set(deps[path]) | additional_imports(raw.decode(), project)
    keep = b.closed(graph)
    check(keep)
    complete = {path: verified[path] for path in keep}
    exact = pin(encode(complete))
    fresh = t.directory(
        private, "matched-" + pin(encode([token, exact, pin(Path(__file__).read_bytes())]))
    )
    targetlib = t.directory(fresh, "library")
    copied = {}
    for path, entry in complete.items():
        guard()
        dest = targetlib
        for part in Path(path).parts[:-1]:
            dest = t.directory(dest, part)
        for key, h in entry["files"].items():
            rel = str(Path(path).parent / key)
            check(
                h == wanted[rel] and t.put(dest, key, t.read(lib / Path(path).parent, key)) == h
            )
            copied[rel] = h
    check(
        {
            str(f.relative_to(targetlib))
            for f in targetlib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
        == copied.keys()
    )
    guard()
    t.put(fresh, "inventory.json", encode(complete))
    return (
        fresh,
        complete,
        dict(
            primary_matches=len(verified),
            files=len(files),
            inventory=fingerprint,
            all_files=pin(encode(files)),
            excluded_before_build=len(expected) - len(deps),
            failures=dict(Counter(failures.values())),
            differences=dict(differences),
            affected=len(affected),
            dependency_holds=len(graph) - len(keep),
            matched_modules=len(complete),
            matched_inventory=exact,
            matched_files=pin(encode(copied)),
            source_index=b.INDEX[project],
            admitted=0,
            uses=[],
        ),
    )
