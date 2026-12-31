"""Resumable extension of exact native libraries. Producer artifacts are digest targets only."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from graphlib import TopologicalSorter
import json, os, time
from pathlib import Path

from . import (
    native_sources as s,
    native_audit as n,
    project_build as b,
    project_audit as a,
    transport as t,
)
from .project_build import artifacts, FLAGS, eb, rr
from .digest_offer import pin, encode, check


def targets(path, wanted):
    target = Path(path).with_suffix(".olean")
    return {k: wanted[str(target.parent / k)] for k in artifacts(target)}


def compile_one(private, guard, project, origin, idx, lib, outdir, path, expected):
    target = Path(path).with_suffix(".olean")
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

    if files != expected:
        t.put(out, "mismatch.json", encode(receipt))
        return "mismatch"
    return out, receipt


def plan(private, guard, project):
    check(project in ("Nyll", "DifferentialGeometry"))
    origin, idx = n.index(private, guard, project)
    records, outputs, scope = s.scope(private, guard, project)
    check(scope.items() <= idx.items() and set(idx) == set(outputs) | {"LICENSE", "NOTICE"})
    old, prior, original, _ = b.plan(private, guard, project)
    check(original.items() <= outputs.items() and all(prior[k] == idx[k] for k in original))
    check(all(v["configuration"]["lakefile_sha256"] == prior["lakefile.toml"] for v in records))
    base, reused, _ = a.audit(private, guard, project, "a")
    wanted = a.targets(records)
    expected = {k: targets(k, wanted) for k in outputs}
    graph = {}
    for path in outputs:
        guard()
        if path in original and path not in reused:
            continue
        data = t.read(origin, idx[path], 4 << 20)
        check(pin(data) == idx[path])
        text = data.decode()
        deps = b.dependencies(project, text)
        if deps is not None:
            graph[path] = deps | a.additional_imports(text, project)
    deps = b.closed(graph)
    check(reused.keys() <= deps.keys() and all(set(deps[k]) <= reused.keys() for k in reused))
    token = pin(
        encode(
            [
                pin(Path(f).read_bytes())
                for f in (
                    __file__,
                    a.__file__,
                    b.__file__,
                    s.__file__,
                    n.__file__,
                    rr.__file__,
                    eb.__file__,
                    t.__file__,
                )
            ]
            + [
                eb.ea.RUNTIME,
                eb.cache.LIBRARY,
                n.INDEX[project],
                pin(encode(expected)),
                pin(encode(reused)),
            ]
        )
    )
    return origin, idx, expected, deps, base, reused, token


def build(private, guard, project, seconds=465):
    check(0 < seconds <= 465)
    deadline = time.monotonic() + seconds
    origin, idx, expected, deps, base, reused, token = plan(private, guard, project)
    root = t.directory(private, "extension-" + token)
    lib = t.directory(root, "library")
    outdir = t.directory(root, "outputs")
    verified = {}
    failures = {}
    print(project, len(reused), len(deps), len(expected), token, flush=True)

    def one(path):
        guard()
        if any(k not in verified for k in deps[path]):
            return "dependency"
        dest = lib
        for part in Path(path).parts[:-1]:
            dest = t.directory(dest, part)
        key = pin(encode(path)) + ".json"
        if (root / key).exists():
            doc = json.loads(t.read(root, key))
            if "held" in doc:
                check(
                    doc["source"] == idx[path]
                    and doc["held"] in {"timeout", "compiler", "mismatch"}
                )
                return doc["held"]
        else:
            if path in reused:
                source = base / "library" / Path(path).parent
                doc = reused[path]
            else:
                result = compile_one(
                    private, guard, project, origin, idx, lib, outdir, path, expected[path]
                )
                if isinstance(result, str):
                    t.put(root, key, encode(dict(source=idx[path], held=result)))
                    return result
                source, doc = result
            check(doc["source"] == idx[path] and doc["files"] == expected[path])
            for name, h in expected[path].items():
                data = t.read(source, name)
                check(pin(data) == h and t.put(dest, name, data) == h)
            t.put(root, key, encode(doc))
        check(doc["source"] == idx[path] and doc["files"] == expected[path])
        for name, h in expected[path].items():
            check(pin(t.read(dest, name)) == h)
        return doc

    sorter = TopologicalSorter(deps)
    sorter.prepare()
    with ThreadPoolExecutor(6) as pool:
        while sorter.is_active() and time.monotonic() < deadline:
            batch = sorted(sorter.get_ready())
            for start in range(0, len(batch), 6):
                guard()
                if time.monotonic() >= deadline:
                    break
                part = batch[start : start + 6]
                for path, res in zip(part, pool.map(one, part), strict=True):
                    if isinstance(res, str):
                        failures[path] = res
                    else:
                        verified[path] = res
                sorter.done(*part)
    guard()
    finished = not sorter.is_active()
    if finished:
        check(
            verified.keys() | failures.keys() == deps.keys()
            and reused.items() <= verified.items()
        )
        files = {str(Path(k).parent / name) for k in verified for name in expected[k]}
        check(
            files
            == {
                str(f.relative_to(lib))
                for f in lib.rglob("*")
                if not f.is_dir() and not f.name.startswith(".pending-")
            }
        )
        t.put(root, "inventory.json", encode(verified))
    report = dict(
        project=project,
        token=token,
        finished=finished,
        matched=len(verified),
        reused=len(verified.keys() & reused.keys()),
        planned=len(deps),
        total=len(expected),
        failures=dict(Counter(failures.values())),
        verified=pin(encode(verified)),
        holds=pin(encode(failures)),
        uses=[],
        admitted=0,
    )
    t.put(root, "holds-" + report["holds"] + ".json", encode(failures))
    receipt = encode(report)
    t.put(root, "progress-" + pin(receipt) + ".json", receipt)
    print(report, pin(receipt), flush=True)
    return root, verified, report
