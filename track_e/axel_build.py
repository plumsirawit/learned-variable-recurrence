"""Rebuild only previously reviewed original Lean sources. No producer executable inputs."""

import json
from pathlib import Path
import re
import time
import tomllib
from . import expansion as e, expansion_smoke as smoke, legacy_build as legacy
from . import released_replay as rr, transport as t
from .digest_offer import check, encode, pin


def imports(text, roots):
    if legacy.DENY.search(text) or re.search(
        r"\b(?:run_meta|initialize_simps_projections|set_option\s+debug|unsafeCast|"
        r"extern|implemented_by|register_option|builtin_command_elab)\b", text
    ):
        return None
    found = re.findall(r"(?m)^\s*import\s+([A-Za-z0-9_.]+)[ \t]*$", text)
    if not found or len(found) != len(re.findall(r"\bimport\b", text)):
        return None
    deps = set()
    for name in found:
        if not re.fullmatch(r"\w+(?:\.\w+)*", name):
            return None
        top = name.split(".")[0]
        if top in roots:
            deps.add(name.replace(".", "/") + ".lean")
        elif top not in {"Mathlib", "Lean", "Init", "Std", "Batteries"}:
            return None
    return deps


def trees(private, guard):
    version, tag, readback = smoke.COPIES["expansion"]
    base = rr.runtime(private, version, e.c.RELEASE, guard)
    check(e.unpack(private, guard, "expansion", tag, verify_only=True) == readback)
    return base, libraries(private)


def libraries(private):
    _, tag, readback = smoke.COPIES["expansion"]
    folder = t.private(private / "mathlib429" / tag)
    check(pin(t.read(folder.parent, tag + "-readback.json")) == readback)
    libs = [folder / ".lake/build/lib/lean", *sorted(folder.glob(".lake/packages/*/.lake/build/lib/lean"))]
    check(len(libs) == 8 and all(f.is_dir() and f.resolve() == f for f in libs))
    return libs


def command(trees, lib, out=None, source=None):
    base, libs = trees
    args = rr.command(base, lib, out, source)
    paths = ["/libproject"]
    for i, f in enumerate(libs):
        path = "/dep" + str(i)
        args[args.index("--proc"):args.index("--proc")] = ["--ro-bind", str(f), path]
        paths.append(path)
    args[args.index("LEAN_PATH") + 1] = ":".join(paths)
    return args


def plan(private, guard, project, scope="volume"):
    check(project in e.c.PROJECTS and scope in {"volume", "wide"})
    doc = e.inventory(private, guard, scope)
    r, paths, _, _ = e.inspect(doc, scope, project)
    check(doc["cache"] == e.inventory(private, guard, "expansion")["cache"])
    base = t.private(private / ("original78-" + r["source_revision"]))
    check(t.read(base, "index-" + scope + ".json") == encode(paths))
    cfg = tomllib.loads(r["configuration"]["lakefile"])
    check(set(cfg) == {"name", "version", "srcDir", "defaultTargets", "lean_lib", "require"})
    check(cfg["name"] == project and cfg["srcDir"] == "formal")
    roots = set(cfg["defaultTargets"])
    check(cfg["lean_lib"] == [dict(name=x) for x in cfg["defaultTargets"]])
    check(roots.isdisjoint({"Mathlib", "Init", "Lean", "Std", "Batteries"}))
    graph, sources, targets = {}, {}, {}
    wanted = legacy.project_audit.targets([r])
    for path, h in paths.items():
        guard()
        raw = t.read(base, h, 4 << 20)
        check(pin(raw) == h)
        if path == "LICENSE":
            continue
        key = e.source_path(path, False)
        check(key.split("/")[0].removesuffix(".lean") in roots)
        graph[key] = imports(raw.decode(), roots)
        sources[key] = (base, h)
        targets[key] = {Path(key).stem + suffix: wanted[key[:-5]+suffix] for suffix in (".olean", ".ilean")}
    deps = legacy.b.closed(graph)
    token = pin(encode([project, scope, r["environment"]["library"], paths, targets, deps,
                        e.RUNTIME429, smoke.COPIES["expansion"], [pin(Path(f).read_bytes()) for f in
                        (__file__, legacy.__file__, legacy.queue.__file__, rr.__file__, e.__file__)]]))
    return sources, targets, deps, token


def build(private, guard, project, scope="volume", seconds=360, pilot=False):
    check(0 < seconds <= 420)
    deadline = time.monotonic() + seconds
    sources, targets, deps, token = plan(private, guard, project, scope)
    check(deps)
    engines = trees(private, guard)
    engine = (project, lambda *args: command(engines, *args))
    return legacy.execute(private, guard, sources, targets, deps, "axel-", token, deadline, pilot, engine)
