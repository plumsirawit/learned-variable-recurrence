"""Reconcile paired private exports. Return only digest commitments and counts."""

from pathlib import Path
import json
import os
import sys

from .digest_offer import check, pin
from .domain_replay import REGISTER, WAVES, WAVE_DRAFT, MID, MID_DRAFT, FRONT, FRONT_DRAFT
from .original import pinned, profile
from .selective import DOMAIN_DRAFT, long_draft, dist

PRODUCER = "b73d9d990a791b92656abe7aa15db5d01d009a60"
VOCAB = "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"


def digest_file(path):
    check(
        path.resolve() == path
        and path.stat().st_uid == os.getuid()
        and not path.stat().st_mode & 0o077
    )
    return pin(path.read_bytes())


def pair(private, label, source, entry, expected, producer, replay):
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
    check(decision["producer"] == producer and decision["replay"] == replay)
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


def reconcile(private, group="domain"):
    reports = Path(__file__).resolve().parents[1] / "reports/track_e"
    if group == "long":
        producer = "462d73c4994dbb61d5a6b1a7fab38873d97af82e"
        reg = pinned(reports / "screening7.json", dist.LONG_REGISTER)
        check(reg.keys() == dist.LONG_SLOTS.keys())
        records, grants = 53, 4
    elif group == "extra":
        producer = "c12aa4ec5a289ef05f2935592646b76b79978937"
        reg = pinned(reports / "screening10.json", dist.EXTRA_REGISTER)
        check(reg.keys() == dist.EXTRA_SLOTS.keys())
        records, grants = 19, 2
    elif group == "parallel":
        from .domain_replay import PAR, PAR_DRAFT

        register, replay = PAR, PAR_DRAFT
        producer = "816ba7551499bd6c47c93a409aa418653b838e85"
        reg = pinned(reports / "screening12.json", register)
        draft = pinned(
            private / "parallel_c/result.json",
            "a0adf70e6bdfa3d0c9fd1e1c2dc0e72faabfea4c2befb8741f54c37635338aa7",
        )
        records, grants = 51, 8
    elif group == "horizontal":
        from .domain_replay import HORIZ, HORIZ_DRAFT

        register, replay = HORIZ, HORIZ_DRAFT
        producer = "5485db96116021a1f262eaf3d04472b17487b55f"
        reg = pinned(reports / "screening11.json", register)
        draft = pinned(
            private / "horizontal_a/result.json",
            "3166d982ea79fabd9c985236ed734f9bc50616356851f27d8fc5de222561ab8b",
        )
        records, grants = 1, 2
    elif group == "front":
        register, replay = FRONT, FRONT_DRAFT
        producer = "c12aa4ec5a289ef05f2935592646b76b79978937"
        reg = pinned(reports / "screening9.json", register)
        draft = pinned(
            private / "front_a/result.json",
            "0200b2d08c9f679ab6e89f1c8a65103f06097d2e0e4c1be2b603544c4443967b",
        )
        records, grants = 4, 2
    elif group == "mid":
        register, replay = MID, MID_DRAFT
        producer = "63a812919dd4e78feda09182b26661ce48f6c7f1"
        reg = pinned(reports / "screening8.json", register)
        draft = pinned(
            private / "mid_a/result.json",
            "9159d42ef8790b7c1649de8faebeac903d6c95fbd4bad8af7ca0c505be84f0da",
        )
        records, grants = 6, 4
    elif group == "wave":
        register, replay = WAVES, WAVE_DRAFT
        producer = "2be35105454da4ff73642cd6f6971014732c4237"
        reg = pinned(reports / "screening6.json", register)
        draft = pinned(
            private / "waves_a/result.json",
            "bfeffc48b89b2d1725aa4d9f3e88e4b2d1427495542b26a7b7ce7490e199ae8b",
        )
        records, grants = 144, 26
    else:
        check(group == "domain")
        register, replay, producer = REGISTER, DOMAIN_DRAFT, PRODUCER
        reg = pinned(reports / "screening5.json", register)
        draft = pinned(
            private / "domains_a/result.json",
            "17e3296c9678575a2c4882df2d83346d0275fb104caa7197cfc573d5015bc777",
        )
        records, grants = 92, 10
    if group not in ("long", "extra"):
        check(draft["register"] == register and draft["replay"] == replay)
    entries = {}
    seen = set()
    for label, entry in reg.items():
        if not entry["retained"]:
            continue
        if group in ("long", "extra"):
            result, _ = long_draft(private, label)
            replay = result["replay"]
            expected = result["inventory"]["replayed"]
        else:
            expected = draft["inventory"][label]["verified"]
        proof, entries["proof_" + label] = pair(
            private, label, False, entry, expected, producer, replay
        )
        dense = dict(expected, input=expected["input"] + expected["answer"], answer=0)
        source, entries["source_" + label] = pair(
            private, label, True, entry, dense, producer, replay
        )
        check(source == proof and not seen.intersection(proof))
        seen.update(proof)
    check(len(seen) == records and len(entries) == grants)
    return entries


if __name__ == "__main__":
    print(json.dumps(reconcile(Path(sys.argv[1]), *sys.argv[2:]), indent=2))
