"""Pinned MathResearch breadth inventory and incremental original source checks."""

import json
from pathlib import Path
import time

from . import axel_build as build, axel_replay, axel_review, math_research as old
from . import expansion as e, transport as t
from .digest_offer import check, pin, encode

REGISTER = "33bbe8113442cf04b51f167d78e8a197c07278700e2937949e5ec6ee6632cca4"
PACKET = "7952562bc276f924bb157ce66143c7cb9c70bae9c82c2f7f7bf35ee403c90716"
PROJECT = "MathResearch"


def inventory(private, guard):
    guard()
    raw = (e.REPORTS / "deliveries82.json").read_bytes()
    check(pin(raw) == REGISTER)
    ((name, digest),) = json.loads(raw)["deliveries"][PACKET]["manifests"].items()
    doc = e.b.read_inventory(
        private, guard, dict(packet=PACKET, manifests={name: dict(digest=digest)}),
        "native-429-cache-inventory", 34515446,
    )
    (r,) = doc["records"]
    old_doc = e.inventory(private, guard, "wide")
    prior, index, diff, _ = e.inspect(old_doc, "wide", PROJECT)
    check(doc["cache"] == old_doc["cache"] and r["project"] == PROJECT)
    check(r["configuration"] == prior["configuration"] and r["source_license"] == e.c.MIT)
    lib = e.c.common(r, prior["origin"], prior["source_revision"], e.c.RELEASE)
    deps = {k.removeprefix(".lake/packages/mathlib/"): v
            for k, v in lib.items() if k.startswith(".lake/packages/")}
    delta = e.c.sidecars(doc["cache"]["library_files"], deps, diff)
    paths = {"LICENSE": e.c.MIT}
    for row in r["source_records"].values():
        name = row["path"]
        key = e.source_path(name, False)
        check(name not in paths and e.b.src.prior.PREFIX + key[:-5] + ".olean" in lib)
        check(row["root_candidate"] and not any(
            row[k] for k in ("protected_signal", "restriction", "unsafe", "provenance", "uses")
        ))
        paths[name] = row["sha256"]
    check(len(paths) - 1 == r["environment"]["native_oleans"] == 3994)
    check(index.items() <= paths.items())
    for key, row in r["source_scope"].items():
        name = row["upstream_path"]
        check(e.source_path(name, False) == key and paths[name] == row["sha256"])
    base = t.private(private / ("original78-" + r["source_revision"]))
    check(t.read(base, "index-wide.json") == encode(index))
    return r, paths, base, index, diff, delta


def recover(private, guard):
    job = inventory(private, guard)
    report = e.c.recover_one(private, guard, job, "original78-", "-breadth")
    return t.put(private, "audit82-breadth.json", encode(report))

def selected_paths(private, guard, native, index):
    from . import extended_link as link
    from .digest_offer import validate

    grants = e.g
    raw = (e.REPORTS / "screening31.json").read_bytes()
    delivery = json.loads((e.REPORTS / "deliveries82.json").read_bytes())
    check(pin(raw) == delivery["screening31"])
    entry = json.loads(raw)["axelresearchbreadth"]
    (packet,) = set(delivery["deliveries"]) - {PACKET}
    folder, pins = grants.w.packet(private, packet, guard)
    name = "e-evidence-20261222-axelresearchbreadth-01"
    (c,) = link.ej.archive(folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    check(len(c["source_reviews"]) == 1)
    batch = folder / c["batch"]
    positives = grants.screen_subset.load(batch, private / "screening2/additional101.json", entry)
    records = {u["handle"]: u for u in validate(entry["offer"], t.read(batch, "screen.jsonl.gz"))}
    paths = []
    for q in c["strict"]:
        guard()
        handle = q["evidence"]["handle"]
        rec = records.pop(handle)
        if handle in positives:
            check(positives.pop(handle) == link.ej.digest(q["evidence"]))
            x, _, _ = link.repository_match(q, rec, c, index, native=native)
            paths.append(x["path"])
    check(not positives and not records and len(paths) == entry["retained"] == 349)
    return paths


def plan(private, guard):
    r, idx, base, _, _, _ = inventory(private, guard)
    check(t.read(base, "index-breadth.json") == encode(idx))
    selected = selected_paths(private, guard, r, idx)
    cfg = build.tomllib.loads(r["configuration"]["lakefile"])
    roots = set(cfg["defaultTargets"])
    check(cfg["name"] == PROJECT and cfg["srcDir"] == "formal")
    check(cfg["lean_lib"] == [dict(name=x) for x in cfg["defaultTargets"]])
    check(roots.isdisjoint({"Mathlib", "Init", "Lean", "Std", "Batteries"}))
    wanted = build.legacy.project_audit.targets([r])
    sources, targets, graph = {}, {}, {}
    for name, digest in idx.items():
        guard()
        raw = t.read(base, digest, 4 << 20)
        check(pin(raw) == digest)
        if name == "LICENSE":
            continue
        path = e.source_path(name, False)
        check(path.split("/")[0].removesuffix(".lean") in roots)
        sources[path] = base, digest
        graph[path] = build.imports(raw.decode(), roots) if axel_review.covered(raw) else None
        targets[path] = {Path(path).stem + ext: wanted[path[:-5] + ext] for ext in (".olean", ".ilean")}
    deps = build.legacy.b.closed(graph)
    check(set(selected) <= sources.keys())
    required = set()
    for name in set(selected) & deps.keys():
        required.update(axel_replay.closure(name, deps))
    deps = {k: deps[k] for k in sorted(required)}
    check(deps)
    lib, prior, _, previous = axel_replay.library(private, guard, PROJECT, old.BUILD)
    reused = {k: prior[k] for k in deps if k in prior}
    for k, row in reused.items():
        check(row["source"] == sources[k][1] and row["files"] == targets[k])
        check(deps[k] == previous[k] and set(deps[k]) <= reused.keys())
    token = pin(encode([REGISTER, old.BUILD, idx, targets, deps, r["environment"]["library"],
                        [pin(Path(f).read_bytes()) for f in (__file__, build.__file__, e.__file__,
                         build.legacy.__file__, build.legacy.queue.__file__, build.rr.__file__)]]))
    return sources, targets, deps, token, lib, reused, selected


def run(private, guard, seconds):
    check(0 < seconds <= 420)
    deadline = time.monotonic() + seconds
    sources, targets, deps, token, lib, reused, _ = plan(private, guard)
    _, _, reviewed = axel_review._rights(
        private, guard, sources, set(deps), PROJECT, old.TREE, old.DOCS
    )
    check(reviewed["modules"] == len(deps) == 1460 and len(reused) == 632)
    check(pin(t.read(private, "audit82-breadth.json")) ==
          "222988a434076264aa09f2a601f40f4ddecb9816e665061b5377dc08526d4361")
    print(token, reviewed["review"], len(reused), flush=True)
    trees = build.trees(private, guard)
    root = t.directory(private, "axel-" + token)
    library = t.directory(root, "library")
    for path, record in reused.items():
        guard()
        dest = library
        for part in Path(path).parts[:-1]:
            dest = t.directory(dest, part)
        for name, digest in record["files"].items():
            raw = t.read(lib / Path(path).parent, name)
            check(pin(raw) == digest and t.put(dest, name, raw) == digest)
        t.put(root, pin(encode(path)) + ".json", encode(record))
    engine = (PROJECT, lambda *args: build.command(trees, *args))
    return build.legacy.execute(private, guard, sources, targets, deps, "axel-", token,
                                deadline, False, engine)
