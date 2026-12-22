"""Build the pinned economics source closure locally. No Lake, downloaded scripts or training."""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from graphlib import TopologicalSorter
from pathlib import Path
import re
from . import cache_unpack as cache, economics_assets as ea, mathlib_cache as mc
from . import released_replay as rr, transport as t
from .digest_offer import pin, check, encode

PREFIX = ".lake/build/lib/lean/"
CONFIG = "de4e0e65c437f080f9cc1b82024a304a627658f1f828543cbe20a2c9de8aae35"
SOURCES = "882622b409cd734e428949dfa9f69891d7f3cd020a49bea13c3745791162f45d"
FLAGS = [
    "-Dpp.unicode.fun=true",
    "-DrelaxedAutoImplicit=false",
    "-DautoImplicit=false",
    "-Dweak.linter.mathlibStandardSet=true",
    "-DmaxSynthPendingDepth=3",
    "-Dlinter.style.longLine=true",
]


def trees(private):
    base = t.private(private / "released_runtime" / ea.ARCHIVE)
    folder = t.private(private / "mathlib436" / "official1")
    check(
        pin(t.read(folder.parent, "official1-verified.json"))
        == "06571385da5e06fea202bc0083d5b556f955eb6ea4f340c1bd59ab0d7b3293b8"
    )
    check(pin(t.read(base, "files.json")) == ea.RUNTIME)
    check(
        pin(Path("/usr/bin/bwrap").read_bytes()) == rr.BWRAP
        and pin(rr.HARNESS_FILE.read_bytes()) == rr.HARNESS
    )
    libs = [
        folder / ".lake/build/lib/lean",
        *sorted(folder.glob(".lake/packages/*/.lake/build/lib/lean")),
    ]
    check(len(libs) == 8 and all(f.is_dir() and f.resolve() == f for f in libs))
    return base, libs


def command(private, lib, out=None, source=None):
    base, libs = trees(private)
    args = rr.command(base, lib, out, source)
    paths = ["/libproject"]
    for i, f in enumerate(libs):
        path = "/lib" + str(i)
        args[args.index("--proc") : args.index("--proc")] = ["--ro-bind", str(f), path]
        paths.append(path)
    args[args.index("LEAN_PATH") + 1] = ":".join(paths)
    return args + FLAGS


def plan(private, guard):
    root = t.private(private / "econ_sources")
    idx = json.loads(t.read(root, ea.REV + ".json"))
    check(pin(encode(idx)) == SOURCES)
    env = mc.inventory(private, guard)["records"]
    modules = {}
    for record in env:
        guard()
        check(pin(record["configuration"]["lakefile"].encode()) == CONFIG)
        check(
            record["source_revision"] == ea.REV and record["compiler"]["release"] == ea.ARCHIVE
        )
        for k, h in record["library_files"].items():
            if k.startswith(PREFIX) and k.endswith(".olean"):
                name = k[len(PREFIX) : -6] + ".lean"
                check(re.fullmatch(r"MathEconLib/[A-Za-z0-9_/]+\.lean", name))
                check(modules.setdefault(name, h) == h)
    deps = {}
    for path in modules:
        guard()
        data = t.read(root, idx[path])
        check(pin(data) == idx[path] and b"Apache" in data[:1000])
        text = data.decode()
        check(
            not re.search(
                r"(?m)^\s*(?:(?:public|private|meta)\s+)*(?:run_cmd|unsafe|initialize|macro|elab|syntax|extern|implemented_by|#eval|#run|axiom)\b",
                text,
            )
        )
        imports = rr.imports(text)
        check(
            all(
                m.split(".")[0]
                in ("MathEconLib", "Mathlib", "Lean", "Init", "Std", "Batteries", "Aesop")
                for m in imports
            )
        )
        deps[path] = [
            m.replace(".", "/") + ".lean" for m in imports if m.startswith("MathEconLib.")
        ]
        check(set(deps[path]) <= modules.keys())
    return idx, modules, deps


def build(private, guard, lane, *, pilot=False):
    check(lane in ("a", "b"))
    idx, expected, deps = plan(private, guard)
    token = pin(
        encode(
            [pin(Path(__file__).read_bytes()), ea.RUNTIME, cache.LIBRARY, SOURCES, CONFIG, lane]
        )
    )
    root = t.directory(private, "econbuild-" + token)
    lib = t.directory(root, "library")
    temp = t.directory(root, "outputs")

    def one(path):
        guard()
        target = Path(path).with_suffix(".olean")
        dest = lib
        for part in target.parts[:-1]:
            dest = t.directory(dest, part)
        name = pin(encode(path)) + ".json"
        if (root / name).exists():
            rec = json.loads(t.read(root, name))
            check(
                rec["source"] == idx[path] and rec["output"] == pin(t.read(dest, target.name))
            )
            for key, digest in rec["files"].items():
                check(pin(t.read(dest, key)) == digest)
            check(rec["matches"] == (rec["output"] == expected[path]))
            return rec
        out = t.directory(temp, "module-" + os.urandom(10).hex())
        setup = dict(name=path[:-5].replace("/", "."), isModule=True, package="matheconlib",
                     options={}, plugins=[], dynlibs=[], importArts={})
        t.put(out, "setup.json", t.encode(setup))
        args = command(private, lib, out, (private / "econ_sources" / idx[path], path))
        args[args.index("--proc"):args.index("--proc")] = ["--chdir", "/src"]
        result = rr.call(
            args + ["--setup", "/out/setup.json", "-o", "/out/" + target.name, path],
            b"",
        )
        check(result is not None)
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
        check(result.returncode == 0 and not result.stderr)
        files = {}
        for f in out.iterdir():
            if f.name.startswith(".pending-") or f.name in ("diagnostic","setup.json"):
                continue
            check(
                f.name
                in {target.name + x for x in ("", ".private", ".server")}
                | {target.stem + ".ir", target.stem + ".ir.sig"}
            )
            files[f.name] = t.put(dest, f.name, t.read(out, f.name))
        rec = dict(
            source=idx[path],
            output=files[target.name],
            files=files,
            log=pin(result.stdout),
            matches=files[target.name] == expected[path],
        )
        guard()
        t.put(root, name, encode(rec))
        return rec

    sorter = TopologicalSorter(deps)
    sorter.prepare()
    built = {}
    with ThreadPoolExecutor(6) as pool:
        while sorter.is_active():
            batch = sorted(sorter.get_ready())
            if pilot:
                batch = batch[:1]
            built.update(zip(batch, pool.map(one, batch), strict=True))
            if pilot:
                break
            sorter.done(*batch)
    digest = pin(encode(built))
    print(
        "built",
        len(built),
        "of",
        len(expected),
        "matching",
        sum(v["matches"] for v in built.values()),
        digest,
        flush=True,
    )
    if not pilot:
        check(built.keys() == expected.keys())
        wanted = {
            str(Path(k).parent / name) for k, rec in built.items() for name in rec["files"]
        }
        actual = {
            str(f.relative_to(lib)) for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
        check(wanted == actual)
        t.put(root, "inventory.json", encode(built))
    return root, built
