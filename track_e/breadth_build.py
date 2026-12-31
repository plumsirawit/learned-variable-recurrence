"""Extend the exact geometry library using a bounded asynchronous dependency queue."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait
from graphlib import TopologicalSorter
import heapq, json, time
from pathlib import Path
from . import (
    native_build as b,
    native_replay as replay,
    geometry_definitions as files,
    transport as t,
)
from .native_build import compile_one
from .digest_offer import check, pin, encode


def plan(private, guard, project):
    check(project == files.b.PROJECT)
    base, reused, info, _ = replay.library(private, guard, project)
    check(
        info["matched_inventory"]
        == "45dd1b1265bd6eae285ad30e21c7de5004f677b1839c1f25dda48b42c14d19df"
    )
    record, origin, idx = files.index(private, guard)
    wanted = b.a.targets([record])
    _, previous, _ = b.s.scope(private, guard, project)
    graph = {}
    expected = {}
    for path, h in idx.items():
        guard()
        data = t.read(origin, h, 4 << 20)
        check(pin(data) == h)
        if path in {"LICENSE", "NOTICE"}:
            continue
        expected[path] = b.targets(path, wanted)
        if path in previous and path not in reused:
            continue
        if path in reused:
            check(reused[path]["source"] == h and reused[path]["files"] == expected[path])
        text = data.decode()
        deps = b.b.dependencies(project, text)
        if deps is not None:
            graph[path] = deps | b.a.additional_imports(text, project)
    deps = b.b.closed(graph)
    check(reused.keys() <= deps.keys() and all(set(deps[k]) <= reused.keys() for k in reused))
    token = pin(
        encode(
            [
                info,
                files.INDEX,
                pin(encode(expected)),
                pin(encode(deps)),
                *[
                    pin(Path(k).read_bytes())
                    for k in (
                        __file__,
                        b.__file__,
                        files.b.__file__,
                        files.__file__,
                        replay.__file__,
                    )
                ],
            ]
        )
    )
    return origin, idx, expected, deps, base, reused, token


def run_graph(deps, worker, guard, deadline, verified, failures):
    sorter = TopologicalSorter(deps)
    sorter.prepare()
    ready = []
    running = {}
    with ThreadPoolExecutor(6) as pool:
        while sorter.is_active():
            guard()
            for path in sorter.get_ready():
                heapq.heappush(ready, path)
            while ready and len(running) < 6 and time.monotonic() < deadline:
                path = heapq.heappop(ready)
                if any(k not in verified for k in deps[path]):
                    failures[path] = "dependency"
                    sorter.done(path)
                    for k in sorter.get_ready():
                        heapq.heappush(ready, k)
                else:
                    running[pool.submit(worker, path)] = path
            if not running:
                break
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for job in done:
                path = running.pop(job)
                res = job.result()
                if isinstance(res, str):
                    failures[path] = res
                else:
                    verified[path] = res
                sorter.done(path)
    return not sorter.is_active()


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

    finished = run_graph(deps, one, guard, deadline, verified, failures)
    guard()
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
