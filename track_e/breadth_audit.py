"""Rehash final geometry library before any subsequent native proof verification."""

import json
from pathlib import Path
from . import breadth_build as audit, transport as t
from .digest_offer import pin, check, encode

RECEIPT = "1cbedd50aad10963b11535af57db270e2156f6af0ed62dbce0abe462672974c5"


def library(private, guard, project="DifferentialGeometry"):
    origin, idx, expected, deps, base, reused, token = audit.plan(private, guard, project)
    root = t.private(private / ("extension-" + token))
    lib = t.private(root / "library")
    inventory = t.read(root, "inventory.json")
    built = json.loads(inventory)
    check(
        encode(built) == inventory
        and built.keys() <= deps.keys()
        and reused.items() <= built.items()
    )
    files = set()
    for path, doc in built.items():
        guard()
        check(
            set(deps[path]) <= built.keys()
            and doc["source"] == idx[path]
            and doc["files"] == expected[path]
        )
        check(t.read(root, pin(encode(path)) + ".json") == encode(doc))
        for name, h in expected[path].items():
            rel = Path(path).parent / name
            check(pin(t.read(lib / rel.parent, name)) == h)
            files.add(rel)
    check(
        files
        == {
            f.relative_to(lib)
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
    )
    raw = t.read(root, "progress-" + RECEIPT + ".json")
    check(pin(raw) == RECEIPT)
    report = json.loads(raw)
    check(
        report["token"] == token and report["verified"] == pin(inventory) and report["finished"]
    )
    check(
        len(built) == report["matched"]
        and len(files) == len(built) * 5
        and len(expected) == report["total"]
    )
    check(len(deps) == report["planned"] and len(reused) == report["reused"])
    holds = t.read(root, "holds-" + report["holds"] + ".json")
    check(
        pin(holds) == report["holds"] and json.loads(holds).keys() == deps.keys() - built.keys()
    )
    return root, built, report, origin


def coverage(private, guard):
    from . import release_wave as w, evidence_join as ej, screen_subset, breadth

    _, built, report, _ = library(private, guard)
    data = (
        Path(__file__).resolve().parents[1] / "reports/track_e/screening26.json"
    ).read_bytes()
    check(pin(data) == "278498dc823fe0c7f0abe586ec1fda9ee54f89b2ad1818ca88103c1fa1c57806")
    entry = json.loads(data)["differentialbreadth"]
    folder, pins = w.packet(
        private, breadth.packets(private)["differentialbreadth"]["packet"], guard
    )
    name = "e-evidence-20261222-differentialbreadth-01"
    (c,) = ej.archive(folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    rows = screen_subset.load(
        folder / entry["offer"]["batch_id"], private / "screening2" / "additional88.json", entry
    )
    found = {}
    for q in c["strict"]:
        guard()
        key = q["evidence"]["handle"]
        if key in rows:
            check(ej.digest(q["evidence"]) == rows[key] and key not in found)
            path = q["row"]["local_receipt"]["path"]
            if path in built:
                check(
                    built[path]["source"]
                    == c["source_reviews"][q["row"]["parent"]]["files"][path]["sha256"]
                )
            found[key] = path in built
    check(found.keys() == rows.keys())
    return dict(
        build=report,
        receipt=RECEIPT,
        selected=len(rows),
        covered=sum(found.values()),
        admitted=0,
        uses=[],
        release=False,
        training_authorization=False,
    )
