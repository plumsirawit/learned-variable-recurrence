"""Reconstruct only the closed Foundation subset without metaprogram extensions."""

from collections import Counter
from pathlib import Path
import json
import os
import re
import time

from . import axel_build, breadth_build as queue, expansion_smoke as smoke
from . import foundation_expansion as f, native_build as native, transport as t
from .digest_offer import check, encode, pin

FLAGS = ["-Dpp.unicode.fun=true", "-DautoImplicit=false",
         "-Dweak.linter.mathlibStandardSet=true", "-Dweak.linter.style.header=false"]


def imports(text):
    # Module-mode files. Keep custom syntax, tactics and unresolved imports out.
    if set(axel_build.legacy.DENY.findall(text)) - {"module"}:
        return None
    if re.search(r"\b(?:run_meta|unsafeCast|register_option|builtin_command_elab|OpenPrivate)\b", text):
        return None
    direct = native.b.dependencies("Foundation", text)
    if direct is None:
        return None
    return direct | native.a.additional_imports(text, "Foundation")


def plan(private, guard):
    doc, r, paths, _, _ = f.inventory(private, guard)
    check(r["configuration"]["lean_options"] == {
        "autoImplicit": False, "pp": {"unicode": {"fun": True}},
        "weak": {"linter": {"mathlibStandardSet": True, "style": {"header": False}}},
    })
    origin = t.private(private / ("original78-" + f.e.FOUNDATION[1]))
    check(t.read(origin, "index-foundationexpansion.json") == encode(paths))
    wanted = native.a.targets([r])
    graph, targets = {}, {}
    for name, h in paths.items():
        guard()
        data = t.read(origin, h, 4 << 20)
        check(pin(data) == h)
        if not name.endswith(".lean"):
            continue
        graph[name] = imports(data.decode())
        targets[name] = native.targets(name, wanted)
        targets[name][Path(name).stem + ".ilean"] = wanted[name[:-5] + ".ilean"]
    deps = native.b.closed(graph)
    check(deps)
    token = pin(encode([paths, targets, deps, doc["cache"]["compiler"], smoke.COPIES["foundation"],
                        [pin(Path(v).read_bytes()) for v in (
                            __file__, f.__file__, queue.__file__, native.__file__, native.b.__file__,
                            native.a.__file__, axel_build.__file__, axel_build.legacy.__file__,
                            native.rr.__file__, f.e.__file__)]]))
    return origin, paths, targets, deps, token


def runtime(private, guard):
    version, tag, digest = smoke.COPIES["foundation"]
    doc = f.e.inventory(private, guard, "foundation")
    base = native.rr.runtime(private, version, doc["cache"]["compiler"]["release"], guard)
    check(f.e.unpack(private, guard, "foundation", tag, verify_only=True) == digest)
    root = t.private(private / f.e.ARCHIVES["foundation"][0] / tag)
    libs = [root / ".lake/build/lib/lean", *sorted(root.glob(".lake/packages/*/.lake/build/lib/lean"))]
    check(len(libs) == 8 and all(d.is_dir() and d.resolve() == d for d in libs))
    return base, libs


def build(private, guard, pilot=True, seconds=180):
    check(0 < seconds <= 360)
    stop = time.monotonic() + seconds
    origin, paths, targets, deps, token = plan(private, guard)
    trees = runtime(private, guard)
    root = t.directory(private, "foundation80-" + token)
    lib = t.directory(root, "library")
    outdir = t.directory(root, "outputs")
    first = next(k for k in sorted(deps) if not deps[k])
    if pilot:
        deps = {first: []}
    else:
        result = json.loads(t.read(root, "pilot.json"))
        check(result["token"] == token and result["matched"] == 1 and result["finished"])

    def one(path):
        guard()
        dest = lib
        for part in Path(path).parts[:-1]:
            dest = t.directory(dest, part)
        key = pin(encode(path)) + ".json"
        h = paths[path]
        if (root / key).exists():
            rec = json.loads(t.read(root, key))
        else:
            out = t.directory(outdir, "unit-" + os.urandom(10).hex())
            setup = dict(name=path[:-5].replace("/", "."), isModule=True, package="Foundation",
                         options={}, plugins=[], dynlibs=[], importArts={})
            t.put(out, "setup.json", t.encode(setup))
            args = axel_build.command(trees, lib, out, (origin / h, path))
            args[args.index("--proc"):args.index("--proc")] = ["--chdir", "/src"]
            stem = "/out/" + Path(path).stem
            result = native.rr.call(args + FLAGS + ["-s8192", "--setup", "/out/setup.json",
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
    done = queue.run_graph(deps, one, guard, stop, ok, holds)
    guard()
    if done and not pilot:
        check(ok.keys() | holds.keys() == deps.keys())
        check({Path(k).parent / n for k in ok for n in targets[k]} ==
              {p.relative_to(lib) for p in lib.rglob("*") if not p.is_dir() and not p.name.startswith(".pending-")})
        t.put(root, "inventory.json", encode(ok))
    report = dict(token=token, finished=done, pilot=pilot, planned=len(deps), matched=len(ok),
                  failures=dict(Counter(holds.values())), verified=pin(encode(ok)),
                  holds=pin(encode(holds)), admitted=0, uses=[], training_authorization=False)
    t.put(root, "holds-" + report["holds"] + ".json", encode(holds))
    raw = encode(report)
    digest = t.put(root, "progress-" + pin(raw) + ".json", raw)
    if pilot and done:
        t.put(root, "pilot.json", raw)
    print(report, digest, flush=True)
    return report
