"""Two independent replay receipts, seven detached MIT grants, distinct objective views."""

import json
from itertools import groupby
from . import released as e, released_replay as rr, released_grants, original_offer, source_lm
from . import transport as t
from .digest_offer import pin, check, encode

REPLAYS = [
    (
        "26317b0ba0b818156a43846d07dec49211f2962bbc882eb575f09db015607d1d",
        "e053701bb782fd66e8061013203004d3de97bdd07420063122db6baad10c54b4",
        "b4874127d8164a5b3b1c25a9418ddd6e9f21b8b3f8279804a24881011bada093",
    ),
    (
        "26317b0ba0b818156a43846d07dec49211f2962bbc882eb575f09db015607d1d",
        "734c3d31dc69e7b9571356f90873f2696dee02250712d54e102be78a9ed72fc2",
        "8df6ad21b90b380b891ecba227f1c2e9c3427705f9d3c0e81898df0ce9692b51",
    ),
]


def verified(private):
    identities = []
    for library, checker, expected in REPLAYS:
        folder = private / ("checks-" + pin(encode([library, rr.GRANTS, checker])))
        raw = t.read(folder, expected + ".json")
        check(pin(raw) == expected)
        doc = json.loads(raw)
        check(
            doc["library"] == library
            and doc["grants"] == rr.GRANTS
            and doc["checker"] == checker
        )
        ids = set(doc["examples"])
        check(len(ids) == doc["verified"] == 206 and doc["counts"] == {"ok": 90})
        identities.append(ids)
    check(len(identities) == 2 and identities[0] == identities[1])
    return identities[0]


def write(
    private, vocab, label, suffix, pair, rows, passed, source, *, replays=REPLAYS, holds=None, license_id="MIT"
):
    check(license_id in ("MIT", "Apache-2.0"))
    check(all(audit["rights"] == license_id for _, audit, _ in rows))
    use = "source_lm" if source else "proof_supervision"
    path = ("dense_" if source else "admit_") + label + "_" + suffix
    root = t.directory(private, path)
    data = []
    origins = []
    audit = {}
    measured = []
    for row in sorted(rows, key=lambda r: r[0]["example_id"]):
        proof = row[0]["example_id"]
        ex, a, r = source_lm.project(row) if source else row
        measured.append((ex, a, r))
        x, y = ex["input_lean"], ex["target_lean"] or ""
        uid = a["original_sha256"]
        check(pin((x + y).encode()) == uid)
        if proof not in passed:
            audit[ex["example_id"]] = "lexical_hold" if holds is None else holds[proof]
            continue
        check(original_offer.clean_checked_original(x, label))
        if not source:
            check(original_offer.clean_checked_original(y, label))
        audit[ex["example_id"]] = "admitted"
        data.append(["source" if source else "whole", uid, x, y])
        origins.append([uid, ex["example_id"], a["source_id"], a["receipt_sha256"]])
    check(len(data) == len({r[1] for r in data}) and len(audit) == len(rows))
    counts = original_offer.lengths(measured, audit, vocab)
    digest = t.put(root, "audit.json", encode(audit))
    files = {
        k: t.put(root, k, b"".join(encode(r) + b"\n" for r in v))
        for k, v in [("direct.jsonl", data), ("ancestry.jsonl", origins)]
    }
    grants = pair["grants"][use]
    parent_label = "bhptscalebhpt" if label == "bhptrecovery" else label
    if label == "foundationclosure":
        parent_label = "foundationexpansion"
    result = dict(
        batch=f'e-{"source" if source else "original"}-{parent_label}-20261222-01',
        producer=pair["producer"],
        packet=pair["packet"],
        offer=grants["manifest"],
        rights=grants["rights"],
        rows=grants["rows"],
        parser=grants["parser"],
        subset=pair["subset"],
        proof_parent=pair["grants"]["proof_supervision"]["manifest"],
        verified=len(data),
        retained=len(rows),
        admitted=len(data),
        audit=digest,
        inventory=counts,
        replay=[r[-1] for r in replays],
        license=license_id,
        vocab_measurement=pin(vocab.read_bytes()),
        files=files,
        teacher=None,
        review="GREEN",
        uses=[use],
        training=False,
        release=False,
    )
    return t.put(root, "manifest.json", encode(result) + b"\n")


def export(private, vocab, suffix, guard):
    guard()
    check(suffix in ("c", "d"))
    d = released_grants.inspect(private, guard)
    check(pin(encode(d)) == rr.GRANTS)
    remaining = verified(private)
    manifests = {}
    for key, group in groupby(e.linked(private, guard), lambda row: row[4]["batch"]):
        guard()
        label = key.split("-")[2]
        rows = []
        passed = set()
        for q, x, r, f, c, entry in group:
            raw = t.read(private / "released_sources", f["sha256"], 4 << 20)
            clean = e.ej.reconstruct(q, x, r, f, raw, []) == "lexical_pass"
            check(clean == (q["example_id"] in remaining))
            if clean:
                remaining.remove(q["example_id"])
                passed.add(q["example_id"])
            ex, a, receipt = original_offer.render(q, raw, x, r)
            check(ex["example_id"] == q["example_id"])
            rows.append((ex, dict(a, rights="MIT"), receipt))
        for source in (False, True):
            manifests[("source_" if source else "") + label] = write(
                private, vocab, label, suffix, d["pairs"][key], rows, passed, source
            )
    guard()
    check(not remaining and len(manifests) == 14)
    print(pin(encode(manifests)))
