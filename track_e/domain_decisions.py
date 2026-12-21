"""Reconcile paired private exports. Return only digest commitments and counts."""

from pathlib import Path
import json
import os
import sys

from .digest_offer import check, pin
from .domain_replay import REGISTER
from .original import pinned, profile
from .selective import DOMAIN_DRAFT

PRODUCER = "b73d9d990a791b92656abe7aa15db5d01d009a60"
VOCAB = "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"


def digest_file(path):
    check(
        path.resolve() == path
        and path.stat().st_uid == os.getuid()
        and not path.stat().st_mode & 0o077
    )
    return pin(path.read_bytes())


def pair(private, label, source, entry, expected):
    base = ("dense_" if source else "admit_") + label + "_"
    a, b = (private / (base + s) for s in ("c", "d"))
    for folder in (a, b):
        check(not any((folder / f).exists() for f in ("STOP", "REVOKED")))
    for name in ("manifest.json", "direct.jsonl", "ancestry.jsonl", "audit.json"):
        check(digest_file(a / name) == digest_file(b / name))
    path = a / "manifest.json"
    manifest = digest_file(path)
    decision = pinned(path, manifest)
    role = "source_lm" if source else "proof_supervision"
    pins = (
        json.loads(Path(__file__).with_name("source_pins.json").read_bytes())[label]
        if source
        else profile(label)
    )
    check(all(decision[k] == v for k, v in pins.items()))
    check(decision["producer"] == PRODUCER and decision["replay"] == DOMAIN_DRAFT)
    check(
        decision["uses"] == [role]
        and decision["review"] == "GREEN"
        and decision["teacher"] is None
    )
    check(
        not decision["training"]
        and not decision["release"]
        and decision["vocab_measurement"] == VOCAB
    )
    check(
        decision["subset"] == entry["subset"]
        and decision["proof_parent"] == profile(label)["offer"]
    )
    check(
        decision["retained"] == decision["verified"] == decision["admitted"] == entry["retained"]
    )
    check(decision["inventory"] == {"admitted": expected})
    for file in ("ancestry.jsonl", "direct.jsonl"):
        check(digest_file(a / file) == decision["files"][file])
    check(digest_file(a / "audit.json") == decision["audit"])
    ids = set()
    for k, u, x, y in map(json.loads, (a / "direct.jsonl").read_bytes().splitlines()):
        check(k == ("source" if source else "whole") and bool(y) != source)
        check(pin((x + y).encode()) == u and u not in ids)
        ids.add(u)
    check(
        len(ids) == entry["retained"]
        and ids == {json.loads(l)[0] for l in (a / "ancestry.jsonl").read_bytes().splitlines()}
    )
    return ids, dict(manifest=manifest, decision=decision)


def reconcile(private):
    reg = pinned(
        Path(__file__).resolve().parents[1] / "reports/track_e/screening5.json", REGISTER
    )
    draft = pinned(
        private / "domains_a/result.json",
        "17e3296c9678575a2c4882df2d83346d0275fb104caa7197cfc573d5015bc777",
    )
    check(draft["register"] == REGISTER and draft["replay"] == DOMAIN_DRAFT)
    entries = {}
    seen = set()
    for label, entry in reg.items():
        if not entry["retained"]:
            continue
        expected = draft["inventory"][label]["verified"]
        proof, entries["proof_" + label] = pair(private, label, False, entry, expected)
        dense = dict(expected, input=expected["input"] + expected["answer"], answer=0)
        source, entries["source_" + label] = pair(private, label, True, entry, dense)
        check(source == proof and not seen.intersection(proof))
        seen.update(proof)
    check(len(seen) == 92 and len(entries) == 10)
    return entries


if __name__ == "__main__":
    print(json.dumps(reconcile(Path(sys.argv[1])), indent=2))
