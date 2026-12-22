"""Local AlphaCentauri compile checks. Only exact outputs of the closed graph count."""

from collections import Counter
from pathlib import Path
import json
import os
import re
import time

from . import alpha_definitions84 as a, foundation_build as b, notation_check as n, transport as t
from .digest_offer import check, encode, pin

READBACK = "abc544a5ed18836d933b96bc821f9335efcbd79717c9081aae8460bf5e2cd787"


def imports(text, parent):
    if not text.startswith("module") or set(b.axel_build.legacy.DENY.findall(text)) - {"module"}:
        return None
    if re.search(r"\b(?:run_meta|unsafeCast|register_option|builtin_command_elab|OpenPrivate)\b", text):
        return None
    names = b.native.rr.imports(text)
    if not names or len(names) != len(re.findall(r"\bimport\b", text)):
        return None
    local = set()
    for name in names:
        top = name.split(".")[0]
        path = name.replace(".", "/") + ".lean"
        if top == "AlphaCentauri":
            local.add(path)
        elif top == "Foundation":
            if path not in parent:
                return None
        elif top != "Mathlib":
            return None
    return local


def plan(private, guard):
    r, origin, idx, _ = a.verified_sources(private, guard)
    lib, _, _, built, _, _ = n.inventory(private, guard)
    check(r["configuration"]["lean_options"] == {
        "autoImplicit": False, "pp": {"unicode": {"fun": True}},
        "weak": {"linter": {"mathlibStandardSet": True, "style": {"header": False}}},
    })
    prefix = "alphacentauri-build-expansion/library/"
    wanted = {k[len(prefix):]: h for k, h in r["library_files"].items() if k.startswith(prefix)}
    check(len(wanted) == 252)
    graph, targets = {}, {}
    for path, h in idx.items():
        guard()
        if not path.endswith(".lean"):
            continue
        data = t.read(origin, h)
        check(pin(data) == h)
        graph[path] = imports(data.decode(), built)
        targets[path] = b.native.targets(path, wanted)
        targets[path][Path(path).stem + ".ilean"] = wanted[path[:-5] + ".ilean"]
        check(len(targets[path]) == 6)
    deps = b.native.b.closed(graph)
    check(deps)
    token = pin(encode([n.BUILD, READBACK, a.cache.DOC, deps, idx, targets,
                        [pin(Path(f).read_bytes()) for f in (__file__, a.__file__, a.cache.__file__,
                         b.__file__, b.queue.__file__, b.axel_build.__file__, b.native.rr.__file__)]]))
    return origin, idx, targets, deps, lib, token


def runtime(private, guard, parent):
    report = a.cache.unpack(private, guard, "check84", verify_only=True)
    check(pin(encode(report)) == READBACK)
    root = t.private(private / a.cache.FOLDER / "check84")
    libs = [parent, root / ".lake/build/lib/lean", *sorted(root.glob(".lake/packages/*/.lake/build/lib/lean"))]
    check(len(libs) == 9 and all(d.is_dir() and d.resolve() == d for d in libs))
    version = b.smoke.COPIES["foundation"][0]
    release = a.cache.inventory(private, guard)["cache"]["compiler"]["release"]
    return b.native.rr.runtime(private, version, release, guard), libs


def run(private, guard, seconds=180):
    check(0 < seconds <= 260)
    stop = time.monotonic() + seconds
    origin, paths, targets, deps, parent, token = plan(private, guard)
    trees = runtime(private, guard, parent)
    root = t.directory(private, "alpha84-" + token)
    print(token, len(deps), flush=True)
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
        else:
            out = t.directory(outdir, "unit-" + os.urandom(10).hex())
            setup = dict(name=path[:-5].replace("/", "."), isModule=True, package="AlphaCentauri",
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
        check(ok.keys() | holds.keys() == deps.keys())
        check({Path(k).parent / n for k in ok for n in targets[k]} ==
              {p.relative_to(lib) for p in lib.rglob("*") if not p.is_dir() and not p.name.startswith(".pending-")})
        t.put(root, "inventory.json", encode(ok))
    report = dict(token=token, finished=done, planned=len(deps), matched=len(ok),
                  failures=dict(Counter(holds.values())), verified=pin(encode(ok)),
                  holds=pin(encode(holds)), admitted=0, uses=[], training_authorization=False)
    t.put(root, "holds-" + report["holds"] + ".json", encode(holds))
    raw = encode(report)
    digest = t.put(root, "progress-" + pin(raw) + ".json", raw)
    print(report, digest, flush=True)
    return report
