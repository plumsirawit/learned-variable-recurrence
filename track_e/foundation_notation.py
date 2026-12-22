"""Offline Foundation extension. Exact, reviewed notation files only."""

from collections import Counter
import json
import os
from pathlib import Path
import time

from . import foundation_build as b, foundation_check as prior, transport as t
from .digest_offer import check, encode, pin

# Pinned Lean 4.37 originals. No general allowance for new syntax.
REVIEW = {
    # The word axiom occurs only in documentation in these two files.
    "FirstOrder/LK/Basic": "76edd60533691fb6ec70587ec80aacff1580a842e8f29ddf163f3b17d0ab0a49",
    "Logic/Calculus": "95c56d0676dd6353846466ecbbe6611b4d6991c7c8e70cf215c88501d8101c83",
    # Quoted conjunction/disjunction, substitution, multiset and operator notation.
    "Logic/LogicSymbol": "92d8eb52e6172a155092defe051fe66bba06655057762f4c8044eef76ca84e7c",
    "SecondOrder/Syntax/Rew": "1f46ea43b00f28a4ef8c21ad7d4d3893657cdd2e4036e3460437f30d1aaf4592",
    "Syntax/Predicate/Rew": "352767760ff14b5253137bd58148939b86883914f4ed5299a37da3f05e313544",
    "Vorspiel/Multiset": "4995cada11f41d85e7381dabeac556d8c8e15902387804b6e8bd847f4ba1ecce",
    "Vorspiel/NotationClass": "a10832fe0ea937ac86cdc94d74929d16af5b5076c2bbc8e9d7656802b80e2f9f",
    # Pure recursion with no explicit imports.
    "Vorspiel/String": "90205c3892e857ac80d352e5cb8dd112788e19df8f700cf4d2b042f11e008c57",
}
FILES = {"Foundation/" + path + ".lean": h for path, h in REVIEW.items()}


def imports(path, data):
    text = data.decode()
    if path not in FILES:
        return b.imports(text)
    check(pin(data) == FILES[path])
    names = b.native.rr.imports(text)
    check(bool(names) == (path != "Foundation/Vorspiel/String.lean"))
    check(all(n.split(".")[0] in {"Foundation", "Mathlib", "Std", "Lean", "Init", "Batteries", "Aesop"}
              and "OpenPrivate" not in n for n in names))
    direct = {n.replace(".", "/") + ".lean" for n in names if n.startswith("Foundation.")}
    check(direct == b.native.a.additional_imports(text, "Foundation"))
    return direct


def plan(private, guard):
    lib, origin, paths, reused = prior.inventory(private, guard)
    _, _, targets, _, _ = b.plan(private, guard)
    check(FILES.items() <= paths.items())
    graph = {}
    for k in targets:
        guard()
        data = t.read(origin, paths[k], 4 << 20)
        check(pin(data) == paths[k])
        graph[k] = imports(k, data)
    deps = b.native.b.closed(graph)
    check(len(deps) == 99 and reused.keys() <= deps.keys() and FILES.keys() <= deps.keys())
    check(all(set(deps[k]) <= reused.keys() for k in reused))
    token = pin(encode([prior.BUILD, deps, paths, targets, pin(Path(__file__).read_bytes()),
                        pin(Path(prior.__file__).read_bytes())]))
    return origin, paths, targets, deps, lib, reused, token


def build(private, guard, seconds=350):
    check(0 < seconds <= 360)
    stop = time.monotonic() + seconds
    origin, paths, targets, deps, base, reused, token = plan(private, guard)
    trees = b.runtime(private, guard)
    root = t.directory(private, "notation81-" + token)
    lib = t.directory(root, "library")
    outdir = t.directory(root, "outputs")

    def one(path):
        guard()
        dest = lib
        for part in Path(path).parts[:-1]:
            dest = t.directory(dest, part)
        key = pin(encode(path)) + ".json"
        h = paths[path]
        if (root / key).exists():
            rec = json.loads(t.read(root, key))
        elif path in reused:
            rec = reused[path]
            check(rec["source"] == h and rec["files"] == targets[path])
            for name, digest in rec["files"].items():
                data = t.read(base / Path(path).parent, name)
                check(pin(data) == digest and t.put(dest, name, data) == digest)
            t.put(root, key, encode(rec))
        else:
            out = t.directory(outdir, "unit-" + os.urandom(10).hex())
            setup = dict(name=path[:-5].replace("/", "."), isModule=True, package="Foundation",
                         options={}, plugins=[], dynlibs=[], importArts={})
            t.put(out, "setup.json", t.encode(setup))
            args = b.axel_build.command(trees, lib, out, (origin / h, path))
            args[args.index("--proc"):args.index("--proc")] = ["--chdir", "/src"]
            stem = "/out/" + Path(path).stem
            result = b.native.rr.call(args + b.FLAGS + ["-s8192", "--setup", "/out/setup.json",
                                    "-o", stem + ".olean", "-i", stem + ".ilean", path], b"")
            guard()
            if result is None:
                rec = dict(source=h, held="timeout")
            elif result.returncode or result.stderr:
                rec = dict(source=h, held="compiler", code=result.returncode,
                           stderr=pin(result.stderr), stdout=pin(result.stdout))
            else:
                files = {k.name: pin(t.read(out, k.name)) for k in out.iterdir()
                         if k.name != "setup.json" and not k.name.startswith(".pending-")}
                rec = dict(source=h, files=files, log=pin(result.stdout))
                if files != targets[path]:
                    rec["held"] = "mismatch"
                else:
                    for name, digest in files.items():
                        check(t.put(dest, name, t.read(out, name)) == digest)
            t.put(root, key, encode(rec))
        check(rec["source"] == h)
        if "held" in rec:
            return rec["held"]
        check(rec["files"] == targets[path])
        for name, digest in rec["files"].items():
            check(pin(t.read(dest, name)) == digest)
        return rec

    ok, holds = {}, {}
    done = b.queue.run_graph(deps, one, guard, stop, ok, holds)
    guard()
    if done:
        check(reused.items() <= ok.items())
        check(ok.keys() | holds.keys() == deps.keys())
        check({Path(k).parent / n for k in ok for n in targets[k]} ==
              {p.relative_to(lib) for p in lib.rglob("*") if not p.is_dir() and not p.name.startswith(".pending-")})
        t.put(root, "inventory.json", encode(ok))
    report = dict(token=token, finished=done, reused=len(reused), planned=len(deps), matched=len(ok),
                  failures=dict(Counter(holds.values())), verified=pin(encode(ok)),
                  holds=pin(encode(holds)), admitted=0, uses=[], training_authorization=False)
    t.put(root, "holds-" + report["holds"] + ".json", encode(holds))
    raw = encode(report)
    digest = t.put(root, "progress-" + pin(raw) + ".json", raw)
    print(report, digest, flush=True)
    return report
