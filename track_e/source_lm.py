"""Separate source-use decision from verified proof parents. No vocabulary fitting."""

from pathlib import Path
import json
import sys
import os
from .original_offer import recover, grants, tables, clean_checked_original, lengths
from .original import profile, directory, pinned
from .digest_offer import pin, encode, check
from .evidence_join import digest, identity
from . import wire

RENDER = "original-outer-declaration-v1"


def project(row):
    e, a, r = row
    original = e["example_id"]
    check(original == a["example_id"] == r["example_id"] and e["kind"] == "proof")
    check(a["receipt_sha256"] == digest(r) and a["result"] == "valid" and a["teacher"] == "none")
    raw = e["input_lean"] + e["target_lean"]
    check(pin(raw.encode()) == a["original_sha256"])
    view = {k: e[k] for k in ("family_id", "problem_id", "proof_id", "environment_id")}
    view.update(kind="source", input_lean=raw, target_lean=None)
    eid = identity(
        "example", dict(view, context_sha256=a["context_sha256"], render_policy_id=RENDER)
    )
    link = dict(
        example_id=eid,
        original=original,
        original_receipt=digest(r),
        handle=r["handle"],
        declaration=a["original_sha256"],
        uses=[],
    )
    audit = dict(
        a,
        example_id=eid,
        permitted_use="source_lm",
        rendered_sha256=digest([raw, None]),
        receipt_sha256=digest(link),
    )
    return dict(view, example_id=eid), audit, link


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


def verify_source(private, label, rows, c, m, g, reg, pins):
    folder = private / ("source_" + label)
    raw = (folder / "manifest.json").read_bytes()
    check(pin(raw) == pins["offer"])
    sm = wire.manifest(raw, dict(json.loads(raw), sha256=pins["offer"]))
    check(sm["render_policy_id"] == RENDER and sm["batch_id"] == f"e-source-{label}-20261221-01")
    for k in (
        "environment_pins",
        "source_revisions",
        "split_policy_id",
        "exclusion_digest",
        "kind",
        "supersedes",
    ):
        check(sm[k] == m[k])
    check(sm["exclusion_digest"] == reg["subset"])
    parser = pinned(folder / (sm["batch_id"] + ".parser.json"), pins["parser"])
    prev = pinned(
        directory(private, label) / (m["batch_id"] + ".parser.json"), profile(label)["parser"]
    )
    check(parser == dict(prev, manifest=pins["offer"]))
    graph = pinned(folder / (sm["batch_id"] + ".rights.json"), pins["rights"])
    check(graph["artifact_sha256"] == pins["offer"])
    check(
        grants(graph, sm, c, pins["offer"], "source_lm")
        == grants(g, m, c, profile(label)["offer"])
    )
    projected = [project(row) for row in rows]
    if "rows" in pins:
        check("rows" in profile(label))
        commitments(
            folder / (sm["batch_id"] + ".rows.json"),
            pins["rows"],
            projected,
            reg["offer"]["roles"]["proof_supervision"],
        )
    else:
        check("rows" not in profile(label))
        tables(sm, projected)
    return sm, projected


def export(label, out, vocab, rows, allowed, reg, manifest, pins, parents, source):
    seen = set()
    positive = []
    ancestry = []
    decisions = {}
    binding = {r["handle"]: r["binding"] for _, _, r in parents}
    for e, a, r in sorted(rows, key=lambda row: row[0]["example_id"]):
        eid = e["example_id"]
        handle = r["handle"]
        if handle not in allowed:
            decisions[eid] = "outside_positive_subset"
            continue
        check(allowed.pop(handle) == binding[handle])
        x = e["input_lean"]
        if source:
            x, y, k = x, "", "source"
        else:
            y, k = e["target_lean"], "whole"
        if not all(clean_checked_original(t, label) for t in ([x] if source else [x, y])):
            decisions[eid] = "lexical_hold"
            continue
        u = pin((x + y).encode())
        check(u == a["original_sha256"])
        if u in seen:
            decisions[eid] = "duplicate_text"
            continue
        seen.add(u)
        decisions[eid] = "admitted"
        positive.append([k, u, x, y])
        ancestry.append([u, eid, a["source_id"], a["receipt_sha256"]])
    check(not allowed)
    counts = lengths(rows, decisions, vocab)
    out.mkdir(mode=0o700)
    (out / "audit.json").write_bytes(encode(decisions))
    files = {}
    for name, items in [("direct.jsonl", positive), ("ancestry.jsonl", ancestry)]:
        data = b"".join(encode(x) + b"\n" for x in items)
        (out / name).write_bytes(data)
        files[name] = pin(data)
    result = dict(
        batch=manifest["batch_id"],
        producer=manifest["producer_commit"],
        **pins,
        subset=reg["subset"],
        proof_parent=profile(label)["offer"],
        verified=len(rows),
        retained=reg["retained"],
        admitted=len(positive),
        audit=digest(decisions),
        inventory=counts,
        vocab_measurement=pin(vocab.read_bytes()),
        files=files,
        teacher=None,
        review="GREEN",
        uses=["source_lm" if source else "proof_supervision"],
        training=False,
        release=False,
    )
    (out / "manifest.json").write_bytes(encode(result) + b"\n")
    print(label, result["uses"], counts)


def build(base, private, accepted, out, vocab, label):
    check(label != "fields")
    rows, allowed, reg, c, m, g = recover(base, private, accepted, label)
    pins = json.loads(Path(__file__).with_name("source_pins.json").read_bytes())[label]
    sm, projected = verify_source(private, label, rows, c, m, g, reg, pins)
    export(label, out, vocab, projected, allowed, reg, sm, pins, rows, True)


if __name__ == "__main__":
    os.umask(0o077)
    build(*map(Path, sys.argv[1:6]), sys.argv[6])
