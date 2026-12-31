"""Reconstruct original project modules in isolated Lean. No Lake execution or admissions."""

from concurrent.futures import ThreadPoolExecutor
from graphlib import TopologicalSorter
import os
import json
from pathlib import Path
import re

from . import (
    project_sources as src,
    economics_build as eb,
    released_replay as rr,
    transport as t,
)
from .digest_offer import pin, encode, check

INDEX = {
    "DifferentialGeometry": "a3b5bff69dd5683dad7d8ad64772a51f70520fe126fd6d1a07c0b93daac3bef6",
    "MathFinLib": "63b092ee926cdf79f80b557844d04ca2e4b75ca6520dedac79813b4c70ad6711",
    "Nyll": "f2c3549b4c2429ad2fda00c450e05c349f770cd697fd789f3d8273fe8c9466f2",
}
FLAGS = {
    "DifferentialGeometry": [
        "-Dpp.unicode.fun=true",
        "-DautoImplicit=false",
        "-DmaxSynthPendingDepth=3",
        "-Dweak.linter.mathlibStandardSet=true",
        "-Dweak.linter.style.header=false",
        "-Dweak.linter.style.longLine=false",
    ],
    "MathFinLib": [
        "-DautoImplicit=false",
        "-DrelaxedAutoImplicit=false",
        "-Dweak.linter.mathlibStandardSet=true",
    ],
    "Nyll": [
        "-Dpp.unicode.fun=true",
        "-DautoImplicit=false",
        "-Dlinter.unusedVariables=true",
        "-Dlinter.missingDocs=true",
        "-Dweak.linter.mathlibStandardSet=true",
    ],
}


def dependencies(project, txt):
    if not re.search(r"(?m)^module\b", txt) or re.search(
        r"(?m)^\s*(?:(?:public|private|meta|noncomputable|protected)\s+)*(?:run_cmd|unsafe|initialize|macro|elab|syntax|extern|implemented_by|#eval|#run|axiom|sorry|admit)\b",
        txt,
    ):
        return None
    imports = rr.imports(txt)
    if not imports or any(
        m.split(".")[0] not in {project, "Mathlib", "Lean", "Init", "Std", "Batteries", "Aesop"}
        for m in imports
    ):
        return None
    return {m.replace(".", "/") + ".lean" for m in imports if m.startswith(project + ".")}


def closed(graph):
    allowed = {k for k, v in graph.items() if v is not None}
    while True:
        subset = {k for k in allowed if graph[k] <= allowed}
        if subset == allowed:
            return {k: sorted(graph[k]) for k in sorted(allowed)}
        allowed = subset


def plan(private, guard, project):
    records, expected, sources = src.scope(private, guard, project)
    root = t.private(private / ("upstream-" + src.PROJECTS[project][1]))
    raw = t.read(root, "index.json")
    check(pin(raw) == INDEX[project])
    idx = json.loads(raw)
    check(sources.items() <= idx.items())
    for entry in records:
        check(entry["compiler"]["release"] == eb.ea.ARCHIVE and not entry["uses"])
        check(idx["LICENSE"] == entry["source_license"])
        if project != "MathFinLib":
            check(idx["NOTICE"] == entry["source_notices"]["sha256"])
            check(idx["lakefile.toml"] == entry["configuration"]["lakefile_sha256"])
    graph = {}
    for path, h in idx.items():
        guard()
        data = t.read(root, h, 4 << 20)
        check(pin(data) == h)
        if path.endswith(".lean"):
            graph[path] = dependencies(project, data.decode())
    check(graph.keys() == expected.keys())
    deps = closed(graph)
    check(deps)
    return root, idx, expected, deps


def artifacts(target):
    return {target.name + x for x in ("", ".private", ".server")} | {
        target.stem + ".ir",
        target.stem + ".ir.sig",
    }


def build(private, guard, project, lane, *, pilot=False):
    check(lane in ("a", "b"))
    origin, idx, expected, deps = plan(private, guard, project)
    token = pin(
        encode(
            [
                pin(Path(f).read_bytes())
                for f in (__file__, src.__file__, eb.__file__, rr.__file__)
            ]
            + [eb.ea.RUNTIME, eb.cache.LIBRARY, INDEX[project], pin(encode(expected)), lane]
        )
    )
    root = t.directory(private, "original-" + token)
    lib = t.directory(root, "library")
    outdir = t.directory(root, "outputs")

    def one(path):
        guard()
        target = Path(path).with_suffix(".olean")
        dest = lib
        for part in target.parts[:-1]:
            dest = t.directory(dest, part)
        key = pin(encode(path)) + ".json"
        if (root / key).exists():
            receipt = json.loads(t.read(root, key))
        else:
            out = t.directory(outdir, "unit-" + os.urandom(10).hex())
            setup = dict(
                name=path[:-5].replace("/", "."),
                isModule=True,
                package=project,
                options={},
                plugins=[],
                dynlibs=[],
                importArts={},
            )
            t.put(out, "setup.json", t.encode(setup))
            args = eb.command(private, lib, out, (origin / idx[path], path))
            check(args[-len(eb.FLAGS) :] == eb.FLAGS)
            args = args[: -len(eb.FLAGS)] + FLAGS[project] + ["-s8192"]
            args[args.index("--proc") : args.index("--proc")] = ["--chdir", "/src"]
            result = rr.call(
                args + ["--setup", "/out/setup.json", "-o", "/out/" + target.name, path], b""
            )
            guard()
            if result is None:
                t.put(out, "timeout.json", encode(dict(source=idx[path])))
                return "timeout"
            if result.returncode or result.stderr or result.stdout:
                t.put(
                    out,
                    "diagnostic",
                    encode(
                        dict(
                            code=result.returncode,
                            stdout=result.stdout.decode(errors="replace"),
                            stderr=result.stderr.decode(errors="replace"),
                        )
                    ),
                )
            if result.returncode or result.stderr:
                return "compiler"
            files = {}
            for f in out.iterdir():
                if f.name.startswith(".pending-") or f.name in ("setup.json", "diagnostic"):
                    continue
                check(f.name in artifacts(target))
                files[f.name] = pin(t.read(out, f.name))
            receipt = dict(source=idx[path], files=files, log=pin(result.stdout))
            if files[target.name] != expected[path]:
                t.put(out, "mismatch.json", encode(receipt))
                return "mismatch"
            for name, h in files.items():
                check(t.put(dest, name, t.read(out, name)) == h)
            t.put(root, key, encode(receipt))
        check(
            receipt["source"] == idx[path] and receipt["files"][target.name] == expected[path]
        )
        for name, h in receipt["files"].items():
            check(name in artifacts(target) and pin(t.read(dest, name)) == h)
        return receipt

    sorter = TopologicalSorter(deps)
    sorter.prepare()
    built = {}
    failures = {}

    # Only verified module receipts unlock a downstream build.
    def checked(path):
        if any(k not in built for k in deps[path]):
            return "dependency"
        return one(path)

    with ThreadPoolExecutor(6) as pool:
        while sorter.is_active():
            batch = sorted(sorter.get_ready())
            if pilot:
                batch = batch[:1]
            for path, answer in zip(batch, pool.map(checked, batch), strict=True):
                if isinstance(answer, str):
                    failures[path] = answer
                else:
                    built[path] = answer
            if pilot:
                check(not failures)
            if pilot:
                break
            sorter.done(*batch)
    guard()
    if not pilot:
        check(built.keys() | failures.keys() == deps.keys())
        wanted = {str(Path(k).parent / name) for k, v in built.items() for name in v["files"]}
        actual = {
            str(f.relative_to(lib))
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
        check(wanted == actual)
        if failures:
            from collections import Counter

            receipt = encode(dict(failed=failures, verified=pin(encode(built))))
            t.put(root, "partial-" + pin(receipt) + ".json", receipt)
            print(project, "partial", dict(Counter(failures.values())), flush=True)
        else:
            t.put(root, "inventory.json", encode(built))
    print(project, lane, len(built), len(deps), len(expected), pin(encode(built)), flush=True)
    check(not failures)
    return root, built
