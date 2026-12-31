"""Reuse only authenticated, dependency-closed compiler outputs. Never reuse proof receipts."""

from pathlib import Path
import json
from . import nested_export as prior, nested_wave as n, released_replay as rr, transport as t
from .digest_offer import check, encode, pin

PLAN = "ca4f8e61a597f7fbbd121fdb7aa3bbeaaa634a8df802640b8ea4482afc2c1abc"
REGISTER = "2b8600a657332b5731d0379971c3b439b04e28f3bcba6791e05ab4a4347eda83"
PACKET = "d79c28289bdd84992c5f7056907408727508fcdee43b3df3c8c7902069e5d3d1"
REPLAY = "877ab4f4524a4287856e036289cf772b637e1dbea8905e7cd579723e1e31e206"


def plan(modules):
    return pin(
        encode(
            [[k, path.name, v, children] for k, (path, v, children) in sorted(modules.items())]
        )
    )


def reusable(modules, inventory):
    ready = {
        key
        for key, (source, _, _) in modules.items()
        if key in inventory
        and inventory[key]["source"] == source.name
        and inventory[key]["status"] == "ok"
    }
    check(all(set(modules[key][2]) <= ready for key in ready))
    return ready


def inventory(private, guard, lane):
    """Reconstruct the digest of the full earlier library before selecting files."""
    check(lane in ("a", "b") and pin(Path(rr.__file__).read_bytes()) == REPLAY)
    checker = pin(encode([REPLAY, pin(Path(n.__file__).read_bytes()), lane]))
    check(checker in dict(prior.CHECKS))
    old = t.private(private / ("nested-" + pin(encode([checker, prior.GRANTS]))))
    records = {}
    for origin, (rev, *_) in n.e.SOURCES.items():
        raw = t.read(private / "released_dependencies", rev + ".json")
        check(pin(raw) == n.deps.INDEX[origin])
        for path, source in json.loads(raw).items():
            if not path.endswith(".lean"):
                continue
            key = (
                ("Tautology", path)
                if origin.endswith("/tautology")
                else tuple(path.split("/", 1))
            )
            marker = pin(encode(key)) + ".json"
            if (old / marker).exists():
                guard()
                record = json.loads(t.read(old, marker))
                check(record["source"] == source and key not in records)
                records[key] = record
    check(
        len(records) == 783
        and pin(encode([[k, records[k]] for k in sorted(records)])) == prior.LIB
    )
    return old, records


def seed(private, guard, lane, modules):
    guard()
    check(plan(modules) == PLAN)
    old, records = inventory(private, guard, lane)
    ready = reusable(modules, records)
    check(len(modules) == 706 and len(ready) == 664)
    root = t.directory(private, "prebuild-" + pin(encode([PLAN, REPLAY, prior.LIB, lane])))
    for key in sorted(ready):
        guard()
        project, path = key
        rec = records[key]
        expected = str(Path(path).with_suffix(".olean"))
        check(expected in rec["outputs"])
        for name, digest in rec["outputs"].items():
            check(
                name
                in {expected + x for x in ("", ".server", ".private")}
                | {str(Path(path).with_suffix(x)) for x in (".ir", ".ir.sig")}
            )
            source = old / project / name
            raw = t.read(source.parent, source.name)
            check(pin(raw) == digest)
            dest = t.directory(root, project)
            for part in Path(name).parts[:-1]:
                dest = t.directory(dest, part)
            check(t.put(dest, source.name, raw) == digest)
        t.put(root, pin(encode(key)) + ".json", encode(rec))
    return root


def prebuild(private, guard, lane, modules):
    root = seed(private, guard, lane, modules)
    engines = rr.preflight(private, guard)
    libs, built = rr.build(private, guard, engines, modules, root, configured=True)
    check(all(r["status"] == "ok" for r in built.values()) and set(built) == set(modules))
    check(
        {(k[0], name) for k, r in built.items() for name in r["outputs"]}
        == {
            (p, str(f.relative_to(lib)))
            for p, lib in libs.items()
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
    )
    digest = pin(encode([[k, built[k]] for k in sorted(built)]))
    guard()
    receipt = dict(
        library=digest,
        plan=PLAN,
        prior=prior.LIB,
        checker=REPLAY,
        register=REGISTER,
        transport=PACKET,
        lane=lane,
        modules=len(built),
        reused=664,
        admitted=0,
        uses=[],
        training_authorization=False,
    )
    print(digest, t.put(root, "prebuild.json", encode(receipt)), flush=True)
