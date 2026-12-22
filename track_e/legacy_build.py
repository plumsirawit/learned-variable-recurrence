"""Two pre-module 4.36 libraries. Rebuild original mathematics offline, never run Lake."""

from collections import Counter
from pathlib import Path
import json, os, re, time
from . import breadth_build as queue, composite_intake as ci, logic_volume as logic
from . import project_build as b, project_audit, transport as t
from .digest_offer import check, pin, encode

LOGIC = "YesMetaZFC"
COMB = "InfinitaryCombinatorics"
FLAGS = ["-Dpp.unicode.fun=true", "-DrelaxedAutoImplicit=false", "-DmaxSynthPendingDepth=3"]
DENY = re.compile(
    r"\b(?:module|prelude|unsafe|axiom|sorry|admit|native_decide|run_cmd|run_tac|run_elab|"
    r"initialize|builtin_initialize|elab|elab_rules|macro|macro_rules|syntax|extern|"
    r"implemented_by|command_elab|term_elab|tactic_elab|evalTactic|IO|lakefile)\b"
    r"|#(?:eval|run|compile|exit|check_failure)\b"
)


def dependencies(project, text):
    check(project in (LOGIC, COMB))
    if DENY.search(text):
        return None
    imports = re.findall(r"(?m)^\s*import\s+([A-Za-z0-9_.]+)[ \t]*$", text)
    allow = {LOGIC, "Init", "Lean", "Std"}
    if project == COMB:
        allow.update({COMB, "Mathlib"})
    if not imports or len(imports) != len(re.findall(r"\bimport\b", text)):
        return None
    deps = set()
    for name in imports:
        if not re.fullmatch(r"\w+(?:\.\w+)*", name) or name.split(".")[0] not in allow:
            return None
        if name.split(".")[0] in (COMB, LOGIC):
            deps.add(name.replace(".", "/") + ".lean")
    return deps


def plan(private, guard):
    v, root, idx = logic.index(private, guard)
    check(v["compiler"]["release"] == b.eb.ea.ARCHIVE)
    check(
        v["build_plan"]["lean_options"]
        == dict(
            maxSynthPendingDepth=3, pp={"unicode": {"fun": True}}, relaxedAutoImplicit=False
        )
    )
    (item,) = ci.candidates(private, guard, "infenv")
    r, files = item[:2]
    comb = t.private(private / ("original75-" + r["source_revision"]))
    check(t.read(comb, "index.json") == encode(files))
    graph, sources, targets = {}, {}, {}
    for project, record, base, paths in ((LOGIC, v, root, idx), (COMB, r, comb, files)):
        wanted = project_audit.targets([record])
        for path, h in paths.items():
            guard()
            raw = t.read(base, h, 4 << 20)
            check(pin(raw) == h)
            if path in {"NOTICE", "LICENSE"}:
                continue
            check(path.startswith(project + "/") and path not in sources)
            graph[path] = dependencies(project, raw.decode())
            sources[path] = (base, h)
            targets[path] = {
                Path(path).stem + suffix: wanted[path[:-5] + suffix]
                for suffix in (".olean", ".ilean")
            }
    check(len(sources) == 331)
    deps = b.closed(graph)
    token = pin(
        encode(
            [
                v["environment"]["library"],
                r["environment"]["library"],
                {k: h for k, (_, h) in sources.items()},
                targets,
                deps,
                [
                    pin(Path(f).read_bytes())
                    for f in (
                        __file__,
                        queue.__file__,
                        b.__file__,
                        b.rr.__file__,
                        b.eb.__file__,
                    )
                ],
            ]
        )
    )
    return sources, targets, deps, token


def compile_one(private, guard, source, lib, outputs, path, expected, *, engine=None):
    guard()
    base, h = source
    check(pin(t.read(base, h, 4 << 20)) == h)
    out = t.directory(outputs, "unit-" + os.urandom(10).hex())
    logic_only = path.startswith(LOGIC + "/")
    setup = dict(
        name=path[:-5].replace("/", "."),
        isModule=False,
        package=engine[0] if engine else (LOGIC if logic_only else "infinitaryCombinatorics"),
        options={},
        plugins=[],
        dynlibs=[],
        importArts={},
    )
    t.put(out, "setup.json", t.encode(setup))
    if engine:
        args = engine[1](lib, out, (base / h, path))
    elif logic_only:
        args = b.rr.command(b.eb.trees(private)[0], lib, out, (base / h, path)) + FLAGS
    else:
        args = b.eb.command(private, lib, out, (base / h, path))
        check(args[-len(b.eb.FLAGS) :] == b.eb.FLAGS)
        args = args[: -len(b.eb.FLAGS)]
    args[args.index("--proc") : args.index("--proc")] = ["--chdir", "/src"]
    stem = "/out/" + Path(path).stem
    result = b.rr.call(
        args
        + [
            "-s8192",
            "--setup",
            "/out/setup.json",
            "-o",
            stem + ".olean",
            "-i",
            stem + ".ilean",
            path,
        ],
        b"",
    )
    guard()
    if result is None:
        t.put(out, "timeout.json", encode(dict(source=h)))
        return "timeout"
    if result.returncode or result.stderr:
        t.put(
            out,
            "diagnostic",
            encode(
                dict(
                    code=result.returncode,
                    source=h,
                    stdout=result.stdout.decode(errors="replace"),
                    stderr=result.stderr.decode(errors="replace"),
                )
            ),
        )
        return "compiler"
    files = {
        f.name: pin(t.read(out, f.name))
        for f in out.iterdir()
        if f.name != "setup.json"
        and not (f.name.startswith(".pending-") and f.samefile(out / "setup.json"))
    }
    doc = dict(source=h, files=files, log=pin(result.stdout))
    if files != expected:
        t.put(out, "mismatch.json", encode(doc))
        return "mismatch"
    return out, doc


def build(private, guard, seconds=360, pilot=False):
    check(0 < seconds <= 420)
    deadline = time.monotonic() + seconds
    sources, targets, deps, token = plan(private, guard)
    check(not any(k.startswith(LOGIC + "/") for k in deps))
    return execute(private, guard, sources, targets, deps, "legacy-", token, deadline, pilot)


def execute(private, guard, sources, targets, deps, prefix, token, deadline, pilot, engine=None):
    root = t.directory(private, prefix + token)
    lib = t.directory(root, "library")
    outputs = t.directory(root, "outputs")
    if pilot:
        deps = {next(k for k in sorted(deps) if not deps[k]): []}
    ok, holds = {}, {}

    def one(path):
        guard()
        dest = lib
        for part in Path(path).parts[:-1]:
            dest = t.directory(dest, part)
        key = pin(encode(path)) + ".json"
        if (root / key).exists():
            doc = json.loads(t.read(root, key))
        else:
            result = compile_one(
                private, guard, sources[path], lib, outputs, path, targets[path], engine=engine
            )
            if isinstance(result, str):
                doc = dict(source=sources[path][1], held=result)
            else:
                folder, doc = result
                check(doc["files"] == targets[path])
                for name, h in targets[path].items():
                    data = t.read(folder, name)
                    check(pin(data) == h and t.put(dest, name, data) == h)
            t.put(root, key, encode(doc))
        check(doc["source"] == sources[path][1])
        if "held" in doc:
            check(doc["held"] in {"timeout", "compiler", "mismatch"})
            return doc["held"]
        check(doc["files"] == targets[path])
        for name, h in targets[path].items():
            check(pin(t.read(dest, name)) == h)
        return doc

    done = queue.run_graph(deps, one, guard, deadline, ok, holds)
    guard()
    if done and not pilot:
        check(ok.keys() | holds.keys() == deps.keys())
        check(
            {Path(k).parent / name for k in ok for name in targets[k]}
            == {
                f.relative_to(lib)
                for f in lib.rglob("*")
                if not f.is_dir() and not f.name.startswith(".pending-")
            }
        )
        t.put(root, "inventory.json", encode(ok))
    report = dict(
        token=token,
        pilot=pilot,
        finished=done,
        total=len(targets),
        planned=len(deps),
        matched=len(ok),
        failures=dict(Counter(holds.values())),
        verified=pin(encode(ok)),
        holds=pin(encode(holds)),
        admitted=0,
        uses=[],
        release=False,
        training_authorization=False,
    )
    t.put(root, "holds-" + report["holds"] + ".json", encode(holds))
    receipt = encode(report)
    t.put(root, "progress-" + pin(receipt) + ".json", receipt)
    print(report, pin(receipt), flush=True)
    return root, ok, report
