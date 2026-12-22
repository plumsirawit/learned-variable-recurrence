"""Local reconstruction for the retained geometry and pruned class-field module closures."""

from collections import Counter
import json
from pathlib import Path
from time import monotonic
from . import recovery87 as rec, breadth_build as queue, native_build as compiler, transport as t
from .digest_offer import pin, encode, check

GEO = rec.b.PROJECT
PREVIOUS = {
    GEO: ("aa57ebe8cde7cdf2a3b6f86e7c71a5a8410f7f00c41bdd5755b019d90a5e586c",
          "52460d098d497cd6a471b6820fdbff1fb1079d18feb46e6293b457d7e583f491"),
    "Nyll": ("68bbbb0040b6c3e1a6a17f26908ca03f4cbed2849188684e2d90b1d998831c11",
             "a1f4fc6c14ba48fceb51787cb5bb1f4e9b166befe434d14e487075be36191155"),
}
SELECTED = (
    "82f72d9297010d895fa3c4e3531690b77e0018061a5bc962a3c0c6b90cb7aeac",
    "91036b29348ec3134db4523215c642f8718d337b17f00809a4a07725f8000c54",
    "f4bebbb1b85f73ea71748e725993026416cce6a9d3244f4ceb0f4ce19d55678f",
    "7997a969fbf600f0a21fff02bfe0cbbca53d512685798b91cb98c5d1dad13a18",
)


def needed(graph, roots):
    # A previously held dependency cannot be restored by entering through a new root.
    closed = compiler.b.closed(graph)
    pending = list(closed.keys() & set(roots))
    answer = {}
    while pending:
        key = pending.pop()
        if key not in answer:
            answer[key] = closed[key]
            pending.extend(closed[key])
    return dict(sorted(answer.items()))


def targets(private, project, idx):
    counts = Counter()
    for i in ([3] if project == "Nyll" else range(3)):
        raw = t.read(private, "selected87-" + str(i) + ".json")
        check(pin(raw) == SELECTED[i])
        for path, digest in json.loads(raw).values():
            check(idx[path] == digest)
            counts[path] += 1
    check(sum(counts.values()) == (194 if project == "Nyll" else 534))
    return counts


def plan(private, guard, project):
    r, _, previous, paths, hashes = rec.scope(private, guard, project)
    origin = t.private(private / ("recovery87-" + r["source_revision"]))
    raw = t.read(origin, "index.json")
    check(pin(raw) == INDEX[project])
    idx = json.loads(raw)
    check(set(idx) == paths | {"LICENSE", "NOTICE"} and hashes.items() <= idx.items())
    token, inventory = PREVIOUS[project]
    base = t.private(private / ("extension-" + token))
    inv = t.read(base, "inventory.json")
    check(pin(inv) == inventory)
    prior = json.loads(inv)
    prefix = rec.PRUNED if project == "Nyll" else rec.b.src.prior.PREFIX
    wanted = {k[len(prefix):]: h for k, h in r["library_files"].items() if k.startswith(prefix)}
    expected, graph = {}, {}
    for path in sorted(paths):
        guard()
        h = idx[path]
        data = t.read(origin, h, 4 << 20)
        check(pin(data) == h)
        expected[path] = compiler.targets(path, wanted)
        if path in previous and path not in prior:
            continue
        if path in prior:
            check(prior[path]["source"] == h and prior[path]["files"] == expected[path])
        text = data.decode()
        deps = compiler.b.dependencies(project, text)
        if deps is not None:
            graph[path] = deps | compiler.a.additional_imports(text, project)
    counts = targets(private, project, idx)
    deps = needed(graph, counts)
    reused = {path: prior[path] for path in deps if path in prior}
    check(deps and all(set(deps[k]) <= reused.keys() for k in reused))
    code = [pin(Path(m).read_bytes()) for m in (
        __file__, rec.__file__, compiler.__file__, compiler.a.__file__, compiler.b.__file__,
        queue.__file__, compiler.eb.__file__, compiler.rr.__file__, t.__file__)]
    anchor = pin(encode([rec.REGISTER, PREVIOUS[project], INDEX[project], SELECTED, expected, deps,
                         compiler.eb.ea.RUNTIME, compiler.eb.cache.LIBRARY, code]))
    return origin, idx, expected, deps, base, reused, anchor

def build(private, guard, project, seconds=465):
    check(0 < seconds <= 465)
    deadline = monotonic() + seconds
    origin, idx, expected, deps, base, reused, token = plan(private, guard, project)
    root = t.directory(private, "verified87-" + token)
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
                result = compiler.compile_one(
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

    finished = queue.run_graph(deps, one, guard, deadline, verified, failures)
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


INDEX = {
    GEO: "b9e241f00d3eaf06b951174c562208ff3697a0cd8d1b0f91660af4b84d1da4da",
    "Nyll": "61f63b2b23b131d23fc7450947c15ecad518f92a5dcc9fa3fbf1a6ea8e8e3ffe",
}
