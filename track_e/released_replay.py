"""Local, offline compiler and proof checks. Project scripts and external binaries excluded."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from graphlib import TopologicalSorter
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
from . import released as e, released_deps as deps, released_grants, transport as t
from .digest_offer import check, encode, pin

RUNTIMES = {
    "4.37.0": "cdc4f241527f901fcc86a0c1617e85440f66da1e8182b61856b0c7755796935c",
    "4.30.0": "bff84b55db2b8f1c3ee2370e75f0a89a1cf367aa2029e27df03b61cbb3b254f4",
}
HARNESS = "f02dbeda6d3e08c02a4f5ef9d6a4bc0f5e92264530aaed1d2b6e48d14300acfc"
BWRAP = "e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71"
GRANTS = "9f6fae8cb92f515a578298ddb249649fdf782f3b5195f56c69a5b396e6fa8402"
HARNESS_FILE = Path(__file__).with_name("Replay.lean")


def runtime(private, version, archive, guard):
    base = t.private(private / "released_runtime" / archive)
    raw = t.read(base, "files.json")
    if version == "4.29.0":
        from .expansion import RUNTIME429, c

        check(archive == c.RELEASE and pin(raw) == RUNTIME429)
    else:
        check(pin(raw) == RUNTIMES[version])
    entries = json.loads(raw)
    check(
        pin(HARNESS_FILE.read_bytes()) == HARNESS
        and pin(Path("/usr/bin/bwrap").read_bytes()) == BWRAP
    )
    for name, h in entries.items():
        path = base / name
        if name.startswith("lib/lean/") or name == "bin/lean":
            check(path.resolve() == path and path.is_file())
            with path.open("rb") as f:
                check(hashlib.file_digest(f, "sha256").hexdigest() == h)
        else:
            check(False)
    check(
        all(
            x.relative_to(base).as_posix() in entries
            for x in (base / "lib/lean").rglob("*")
            if not x.is_dir() and not x.name.startswith(".pending-")
        )
    )
    guard()
    return base


def command(base, lib=None, out=None, source=None):
    opts = [
        "/usr/bin/prlimit",
        "--cpu=45",
        "--as=8589934592",
        "--core=0",
        "--fsize=67108864",
        "--",
        "/usr/bin/bwrap",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--cap-drop",
        "ALL",
    ]
    for src, dst in [
        ("/lib", "/lib"),
        ("/lib64", "/lib64"),
        (base / "bin/lean", "/rt/bin/lean"),
        (base / "lib/lean", "/rt/lib/lean"),
        (HARNESS_FILE, "/Replay.lean"),
    ]:
        opts += ["--ro-bind", str(src), dst]
    if source is not None:
        opts += ["--ro-bind", str(source[0]), "/src/" + source[1]]
    if lib is not None:
        opts += ["--ro-bind", str(lib), "/libproject"]
    if out is not None:
        opts += ["--bind", str(out), "/out"]
    opts += [
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--remount-ro",
        "/",
        "--setenv",
        "LEAN_NUM_THREADS",
        "1",
        "--setenv",
        "LEAN_SYSROOT",
        "/rt",
        "--setenv",
        "LEAN_PATH",
        "/libproject",
        "--",
        "/rt/bin/lean",
        "-j1",
    ]
    return opts


def call(command, raw):
    try:
        return subprocess.run(command, env={}, input=raw, capture_output=True, timeout=55)
    except subprocess.TimeoutExpired:
        return None


def preflight(private, guard):
    engines = {}
    for _, _, version, archive, commit in e.SOURCES.values():
        base = runtime(private, version, archive, guard)
        check(pin(HARNESS_FILE.read_bytes()) == HARNESS)
        sample = b"theorem probe : True := by trivial"
        req = str(len(sample)).encode() + b" probe\x00" + sample
        result = call(command(base) + ["--run", "/Replay.lean"], req)
        check(result is not None)
        if result.returncode or not result.stdout.endswith(b"COMPLETE\n") or result.stderr:
            # This probe uses only our static harness and a synthetic truth.
            print(version, result.stdout[:350], result.stderr[:200], flush=True)
            check(False)
        check(result.stdout.startswith(b"CHECKED "))
        engines[version] = base
    return engines


def imports(text):
    return re.findall(r"(?m)^[ \t]*(?:public[ \t]+)?import[ \t]+(?:all[ \t]+)?([\w.]+)", text)


def closure(private, guard, *, inputs=None):
    root = private / "released_dependencies"
    index = {s: deps.validate(root, s, guard) for s in deps.INDEX}
    modules = {}
    tasks = defaultdict(list)

    def visit(project, origin, path):
        check(re.fullmatch(r"[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)*\.lean", path))
        key = (project, path)
        if key in modules:
            return
        prefix = "" if project == "Tautology" else project + "/"
        file = index[origin][prefix + path]
        raw = t.read(root, file, 4 << 20)
        check(pin(raw) == file)
        text = raw.decode()
        check(
            not re.search(
                r"\b(?:run_cmd|unsafe|initialize|native_decide|macro|elab|syntax|extern|implemented_by)\b|#(?:eval|run)|\bIO\.",
                text,
            )
        )
        required = []
        for mod in imports(text):
            if mod.split(".")[0] not in ("Lean", "Std", "Init"):
                dep = mod.replace(".", "/") + ".lean"
                required.append((project, dep))
        modules[key] = (root / file, e.SOURCES[origin][2], required)
        for _, rel in required:
            visit(project, origin, rel)

    entries = inputs if inputs is not None else e.positives(private, guard)
    for q, x, r, f in entries:
        if inputs is None:
            e.validate_origin(r, x["path"], f)
        raw = t.read(root, f["sha256"], 4 << 20)
        check(index[r["origin"]][f["upstream_path"]] == f["sha256"])
        visit(r["project"], r["origin"], x["path"])
        if e.ej.reconstruct(q, x, r, f, raw, []) == "lexical_pass":
            tasks[(r["project"], x["path"])].append((q, x))
    if inputs is None:
        check(len(modules) == 234 and sum(map(len, tasks.values())) == 206)
    return modules, tasks


def compiler_options(project, configured):
    # Fixed locally reviewed flags, never commands or options from the transport.
    if configured and project == "BHPT":
        return [
            "--memory=4096",
            "-DwarningAsError=true",
            "-Dbackward.privateInPublic=true",
            "-Dbackward.privateInPublic.warn=false",
            "-Dbackward.proofsInPublic=true",
        ]
    return []


def build(private, guard, engines, modules, root, *, configured=False):
    libraries = {k: t.directory(root, k) for k in e.LIBS}
    temp = t.directory(root, "outputs")
    built = {}
    sorter = TopologicalSorter({key: deps for key, (_, _, deps) in modules.items()})
    sorter.prepare()

    def one(key):
        guard()
        project, path = key
        source, version, imports = modules[key]
        lib = libraries[project]
        if any(built[x]["status"] != "ok" for x in imports):
            return dict(status="blocked")
        marker = pin(encode(key)) + ".json"
        if (root / marker).exists():
            record = json.loads(t.read(root, marker))
            check(record["source"] == source.name)
            for name, digest in record["outputs"].items():
                check(pin(t.read((lib / name).parent, (lib / name).name)) == digest)
            return record
        out = t.directory(temp, "build-" + os.urandom(10).hex())
        stem = Path(path).stem
        result = call(
            command(engines[version], lib, out, (source, path))
            + compiler_options(project, configured)
            + ["--root=/src", "-o", "/out/" + stem + ".olean", "/src/" + path],
            b"",
        )
        if result is None:
            return dict(status="timeout")
        if result.returncode or result.stderr or not (out / (stem + ".olean")).is_file():
            t.put(
                out,
                "failure.json",
                encode(
                    dict(
                        code=result.returncode,
                        stdout=pin(result.stdout),
                        stderr=pin(result.stderr),
                    )
                ),
            )
            return dict(status="compiler")
        dest = lib / Path(path).parent
        dest.mkdir(parents=True, exist_ok=True)
        outputs = {}
        for file in out.iterdir():
            check(
                file.name.startswith(stem + ".")
                and file.name[len(stem) :]
                in (".olean", ".olean.private", ".olean.server", ".ir", ".ir.sig")
            )
            raw = t.read(out, file.name)
            outputs[str((dest / file.name).relative_to(lib))] = t.put(dest, file.name, raw)
        record = dict(status="ok", outputs=outputs, source=source.name)
        t.put(root, marker, encode(record))
        return record

    with ThreadPoolExecutor(6) as pool:
        while sorter.is_active():
            wave = sorter.get_ready()
            for key, outcome in zip(wave, pool.map(one, wave)):
                built[key] = outcome
            sorter.done(*wave)
            guard()
    print(dict(Counter(b["status"] for b in built.values())), flush=True)
    return libraries, built


def run(private, guard):
    check(pin(encode(released_grants.inspect(private, guard))) == GRANTS)
    modules, tasks = closure(private, guard)
    engines = preflight(private, guard)
    root = t.directory(
        private, "libs-" + pin(encode([HARNESS, RUNTIMES, deps.INDEX, "isolated-release-v2"]))
    )
    libs, built = build(private, guard, engines, modules, root)
    print(len(tasks), len(built))


def targets(raw, rows):
    wanted = {}
    for q, x in rows:
        s = q["row"]["syntax"]
        start, a = s["statement"]
        head = raw[start:a].decode()
        m = re.match(r"^(?:@\[[^\n]*?\] +)?(?:public +)?(theorem) +([A-Za-z_][\w'?!]*)\s", head)
        if not m or m[2] != x["name"].split(".")[-1]:
            continue
        pos = start + len(head[: m.start(1)].encode())
        span = [pos, *s["assignment"], *s["term"]]
        check(span[-1] not in wanted and span[-1] == x["offsets"][-1])
        wanted[span[-1]] = (
            span,
            x["name"],
            e.ej.digest(q["type"]),
            sorted(x["axioms"]),
            q["example_id"],
        )
    return wanted


def compare(stdout, wanted):
    found = []
    for line in stdout.splitlines():
        if line.startswith(b"CHECKED "):
            span, name, ty, ax = json.loads(line[8:])
            target = wanted.pop(span[-1], None)
            check(target is not None)
            if (span, name, e.ej.digest(ty), sorted(ax)) == target[:4] and set(
                ax
            ) <= e.ej.AXIOMS:
                found.append(target[-1])
    return sorted(found)


def verify(private, guard):
    check(pin(encode(released_grants.inspect(private, guard))) == GRANTS)
    modules, tasks = closure(private, guard)
    root = t.directory(
        private, "libs-" + pin(encode([HARNESS, RUNTIMES, deps.INDEX, "isolated-release-v2"]))
    )
    return check_modules(
        private, guard, modules, tasks, root, GRANTS, pin(Path(__file__).read_bytes())
    )


def check_modules(private, guard, modules, tasks, root, grants, checker, *, configured=False):
    engines = preflight(private, guard)
    libs, built = build(private, guard, engines, modules, root, configured=configured)
    expected = {(key[0], name) for key, rec in built.items() for name in rec.get("outputs", {})}
    check(all(rec["status"] == "ok" for rec in built.values()))
    actual = {
        (project, str(f.relative_to(lib)))
        for project, lib in libs.items()
        for f in lib.rglob("*")
        if not f.is_dir() and not f.name.startswith(".pending-")
    }
    check(expected == actual)
    binding = pin(encode([[k, built[k]] for k in sorted(built)]))
    receipts = t.directory(private, "checks-" + pin(encode([binding, grants, checker])))

    def one(key):
        guard()
        project, path = key
        source, version, imports = modules[key]
        if any(built[d]["status"] != "ok" for d in imports):
            return dict(status="blocked", ok=[])
        raw = source.read_bytes()
        check(pin(raw) == source.name)
        wanted = targets(raw, tasks[key])
        if not wanted:
            return dict(status="header", ok=[])
        req = "\n".join(f"{n} {v[1]}" for n, v in sorted(wanted.items()))
        request = req.encode() + b"\x00" + raw[: max(wanted)]
        marker = pin(encode([key, pin(request)])) + ".json"
        if (receipts / marker).exists():
            return json.loads(t.read(receipts, marker))
        result = call(
            command(engines[version], libs[project]) + ["--run", "/Replay.lean"], request
        )
        if result is None:
            return dict(status="timeout", ok=[])
        if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
            return dict(status="compiler", ok=[])
        ok = compare(result.stdout, wanted)
        record = dict(
            status="ok" if len(ok) == len(tasks[key]) else "partial",
            ok=ok,
            source=source.name,
            request=pin(request),
            output=pin(result.stdout),
            library=binding,
        )
        guard()
        t.put(receipts, marker, encode(record))
        return record

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(one, sorted(tasks)))
    ok = sorted(x for r in results for x in r["ok"])
    check(len(ok) == len(set(ok)))
    counts = dict(Counter(r["status"] for r in results))
    receipt = dict(
        verified=len(ok),
        counts=counts,
        library=binding,
        grants=grants,
        checker=checker,
        receipts=pin(encode(results)),
        examples=ok,
        uses=[],
        admitted=0,
    )
    guard()
    name = pin(encode(receipt))
    t.put(receipts, name + ".json", encode(receipt))
    print(name, {k: v for k, v in receipt.items() if k != "examples"})
    return name, receipt
