"""Recover only the positively screened Fields rows under detached row commitments."""

import json
import os
from pathlib import Path
import sys

from . import evidence_join as ej, digest_offer, screen_subset, wire
from .original import profile, pinned, directory, REPLAY
from .original_offer import grants, render
from .source_lm import verify_source, export
from .digest_offer import check, pin
from .evidence_join import digest

DRAFT = "ef7c34c9d6d6b3d93bea3a20996f2127480ee39766ed6df11fe7e74cd019190c"


def commitments(path, expected, rows, n):
    leaves = pinned(path, expected)
    check(len(leaves) == n and all(len(leaf) == 4 for leaf in leaves))
    keys = [leaf[0] for leaf in leaves]
    check(keys == sorted(set(keys)))
    binding = {k: hashes for k, *hashes in leaves}
    for row in rows:
        e, a, r = row
        check(e["example_id"] == a["example_id"] == r["example_id"])
        check(binding.pop(e["example_id"]) == [digest(o) for o in row])


def run(base, private, accepted, frontier, out, vocab):
    regfile = Path(__file__).resolve().parents[1] / "reports/track_e/screening2.json"
    for job in ("draft_a", "draft_b"):
        audit = pinned(private / job / "receipt.json", DRAFT)
        check(audit["tool"] == REPLAY and audit["profile"] == "draft")
        ids = set(pinned(private / job / "ids.json", audit["ids"]))
    reg = pinned(regfile, audit["register"])["fields"]
    allowed = screen_subset.load(accepted / "fields", private / "screening2/additional0.json", reg)
    records = {
        r["handle"]: r
        for r in digest_offer.validate(
            reg["offer"], (accepted / "fields/screen.jsonl.gz").read_bytes()
        )
    }
    pins = profile("fields")
    folder = directory(private, "fields")
    m = pinned(folder / "manifest.json", pins["offer"])
    wire.manifest((folder / "manifest.json").read_bytes(), dict(m, sha256=pins["offer"]))
    check(
        m["exclusion_digest"] == reg["subset"] and m["batch_id"] == "e-original-fields-20261221-01"
    )
    g = pinned(folder / (m["batch_id"] + ".rights.json"), pins["rights"])
    parser = pinned(folder / (m["batch_id"] + ".parser.json"), pins["parser"])
    check(g["artifact_sha256"] == parser["manifest"] == pins["offer"])
    check(parser["screening"] == reg["offer"]["batch_id"])
    (c,) = [
        p
        for p in ej.archive(private / "evidence_a", ej.MANIFEST, "crosswalk.json.xz", 3)
        if p["batch"] == parser["screening"]
    ]
    sources = grants(g, m, c, pins["offer"])
    root = base / "ready/runtime"
    trusted = {v[0] for v in pinned(frontier, ej.FRONTIER)["inputs"]}
    rows = []
    for q in c["strict"]:
        u = q["evidence"]["handle"]
        x, r, f = ej.match(q, records.pop(u), c)
        check(sources[q["source_id"]]["review"] == f)
        if u not in allowed:
            continue
        check(q["example_id"] in ids and r["origin"] == "leanprover-community/mathlib4")
        check(
            r["revision"] == "0c200c9b54fe785fbaeea52be8f47c60245788bc"
            and r["license"] == pin((root / "LICENSE").read_bytes())
        )
        path = ej.source_path(x["path"], r["origin"], {r["origin"]: root}, trusted)
        check(path is not None)
        raw = ej.read_source(path)
        ev = parser["modules"][x["path"]]
        check(pin(raw[: ev["prefix_end"]]) == ev["prefix_sha256"])
        ej.reconstruct(q, x, r, f, raw, [])
        rows.append(render(q, raw, x, r))
    check(not records and len(rows) == len(allowed) == 11)
    commitments(folder / (m["batch_id"] + ".rows.json"), pins["rows"], rows, 177)
    sp = json.loads(Path(__file__).with_name("source_pins.json").read_bytes())["fields"]
    sm, projected = verify_source(private, "fields", rows, c, m, g, reg, sp)
    commitments(
        private / "source_fields" / (sm["batch_id"] + ".rows.json"), sp["rows"], projected, 177
    )
    for source, items, meta, prefix, info in [
        (False, rows, m, "admit_", pins),
        (True, projected, sm, "dense_", sp),
    ]:
        target = private / (prefix + "fields_" + out)
        export(
            "fields",
            target,
            vocab,
            items,
            dict(allowed),
            reg,
            meta,
            dict(info, replay=DRAFT),
            rows,
            source,
        )


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:5]), sys.argv[5], Path(sys.argv[6]))
