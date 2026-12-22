"""Synthetic controls only. No native project files or protected mounts."""

import json
from . import expansion as e, definition_replay as d, extended_command as ext
from . import released_replay as rr, transport as t
from .digest_offer import check, encode, pin

COPIES = {
    "expansion": (
        "4.29.0",
        "native78b",
        "c11669993c8619ef58022d58563ebbda3dd48fe1625ee266d82057bf2322b046",
    ),
    "foundation": (
        "4.37.0",
        "native78b",
        "3e1b8cdcff05cb221511c5c2a9809deccd7a15df0065d6bd9b844d7cf000197a",
    ),
}


def frame():
    raw = b"import Mathlib.Tactic.Lemma\n"
    req = []
    proofs, definitions = {}, {}
    for keyword, name in (("theorem", "alpha"), ("lemma", "beta"), ("def", "gamma")):
        start = len(raw)
        raw += f"{keyword} {name} : (let n := 1; n = 1) ".encode()
        a = len(raw)
        raw += b":= by rfl"
        req.append(f"{len(raw)} {name}")
        if keyword == "def":
            n = start + len(keyword) + 1
            definitions[name] = [start, n, n + len(name), a, a + 2, len(raw)]
        else:
            proofs[name] = [start, a, a + 2, a + 3, len(raw)]
        raw += b"\n"
    return "\n".join(req).encode() + b"\0" + raw, proofs, definitions


def run(private, guard, scope):
    version, tag, readback = COPIES[scope]
    doc = e.inventory(private, guard, scope)
    base = rr.runtime(private, version, doc["cache"]["compiler"]["release"], guard)
    check(e.unpack(private, guard, scope, tag, verify_only=True) == readback)
    folder = t.private(private / e.ARCHIVES[scope][0] / tag)
    libs = [
        folder / ".lake/build/lib/lean",
        *sorted(folder.glob(".lake/packages/*/.lake/build/lib/lean")),
    ]
    check(all(f.is_dir() and f.resolve() == f for f in libs))
    raw, proofs, definitions = frame()
    results = {}
    for file, h, prefix, extra, expected in (
        (ext.HARNESS, ext.HARNESS_DIGEST, b"CHECKED ", [], proofs),
        (d.HARNESS, d.ENGINE, b"DEFINED ", ["source"], definitions),
    ):
        guard()
        check(pin(file.read_bytes()) == h)
        args = rr.command(base)
        args[args.index(str(rr.HARNESS_FILE))] = str(file)
        paths = []
        for i, lib in enumerate(libs):
            dest = "/dep" + str(i)
            args[args.index("--proc") : args.index("--proc")] = ["--ro-bind", str(lib), dest]
            paths.append(dest)
        args[args.index("LEAN_PATH") + 1] = ":".join(paths)
        result = rr.call(args + ["-s8192", "--run", "/Replay.lean", *extra, "Control.Smoke"], raw)
        check(result is not None)
        if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
            print(
                "control failure",
                version,
                file.name,
                result.returncode,
                pin(result.stdout),
                pin(result.stderr),
            )
            t.put(
                private,
                "control-" + pin(result.stdout + result.stderr),
                result.stdout + result.stderr,
            )
            check(False)
        rows = [
            json.loads(line[len(prefix) :])
            for line in result.stdout.splitlines()
            if line.startswith(prefix)
        ]
        check(len(rows) == len(expected))
        check(
            ({r[1]: r[0] for r in rows} if not extra else {r[0]: r[1] for r in rows}) == expected
        )
        results[h] = pin(result.stdout)
    guard()
    return t.put(private, "controls78-" + scope + ".json", encode(results))


def verify_audit(private, guard):
    """Reconcile the two stages without counting the overlapping modules twice."""
    summary = (e.REPORTS / "expansion78.json").read_bytes()
    check(pin(summary) == "51be6734c33bed336d0262c640425798ec22b62f6728da3944380abf60e13632")
    report = json.loads(summary)
    check(not report["admitted"] and not report["uses"] and report["deliveries"] == e.DELIVERIES)
    docs = {}
    unique = set()
    for scope, (_, _, projects) in e.SCOPES.items():
        doc = docs[scope] = e.inventory(private, guard, scope)
        for project in projects:
            guard()
            r, paths, diff, delta = e.inspect(doc, scope, project)
            a = report["scopes"][scope][project]
            root = t.private(private / ("original78-" + r["source_revision"]))
            check(
                pin(t.read(root, "index-" + scope + ".json")) == a["index"] == pin(encode(paths))
            )
            check(
                a["library"] == r["environment"]["library"]
                and a["license"] == r["source_license"]
            )
            check(a["delta"] == delta and a["checksum_sidecars"] == diff and not a["admitted"])
            for name, h in paths.items():
                guard()
                check(pin(t.read(root, h, 4 << 20)) == h)
                if name.endswith(".lean"):
                    unique.add((project, name))
            raw = t.read(private, "audit78-" + scope + "-" + project + ".json")
            check(dict(json.loads(raw), receipt=pin(raw)) == a)
        if scope in COPIES:
            version, tag, receipt = COPIES[scope]
            c = report["controls"][scope]
            saved = t.read(private / e.ARCHIVES[scope][0], tag + "-readback.json")
            check(
                pin(saved) == c["readback_pin"] == receipt and c["readback"] == json.loads(saved)
            )
            check(
                c["version"] == version
                and c["control"] == pin(t.read(private, "controls78-" + scope + ".json"))
            )
    check(docs["expansion"]["cache"] == docs["volume"]["cache"])
    for earlier in docs["expansion"]["records"]:
        (later,) = [r for r in docs["volume"]["records"] if r["project"] == earlier["project"]]
        for key in ("library_files", "source_records"):
            check(earlier[key].items() <= later[key].items())
    guard()
    check(len(unique) == 1405)
    return len(unique)
