"""Publish only an aggregate register after two matching candidate selection passes."""

import datetime as dt
import json
from pathlib import Path
from .custody_return import immutable
from .custody_run import private, active, Z
from .corpus import sha
from .shards import require


def event(label):
    active()
    path = private(Z / "audit" / (label + ".end"))
    data = json.loads(path.read_bytes())
    require(
        data["exit"] == 0
        and not data["manual_pairs"]
        and not data["scoring"]
        and not data["student"]
    )
    root = private(Z / "work" / label)
    record = private(root / "receipt.json")
    require(sha(record) == data["receipt"])
    receipt = json.loads(record.read_bytes())

    def stamp(t):
        return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(
            timespec="seconds"
        )

    note = dict(
        job=label,
        task=data["task"],
        start_utc=stamp(data["started"]),
        end_utc=stamp(data["ended"]),
        exit=0,
        audit=sha(path),
        manual_pairs=0,
        scoring=False,
        model_uses=[],
    )
    return root, data, receipt, note


def register(private_root, guard, previous, current, labels, number, output, exposure):
    from track_e import screen_subset

    guard()
    old, oa, prior, _ = event(previous)
    a, aa, doc, an = event(current + "_a")
    b, ba, copy, bn = event(current + "_b")
    require(all(x["task"] == "selection" for x in (oa, aa, ba)))
    require(aa["args"] == ba["args"] == oa["args"] + [k + "_result" for k in labels])
    require(aa["receipt"] == ba["receipt"] and doc == copy)
    require(not doc["uses"] and not doc["training_authorization"])
    require(
        prior["files"].items() <= doc["files"].items()
        and prior["counts"].items() <= doc["counts"].items()
    )
    start = len(oa["args"]) - 3
    require(len(doc["files"]) == len(prior["files"]) + len(labels))
    for name, digest in doc["files"].items():
        guard()
        require(sha(private(a / name)) == sha(private(b / name)) == digest)
        if name in prior["files"]:
            require(sha(private(old / name)) == digest)
    log = json.loads(exposure.read_bytes())
    require(log["selection"] == prior["counts"])
    if len(aa["args"]) > 114:
        from .custody.external import AMENDMENT
        require(doc["amendment"] == AMENDMENT)
        log["ordinary_library_amendment"] = dict(receipt=AMENDMENT, exposure="e_opt/reuse1.json")
    notes = [an, bn]
    result = {}
    for i, label in enumerate(labels, start):
        guard()
        src = private(Z / "accepted" / label)
        folder, data, receipt, note = event(label + "_result")
        _, intake, candidate, ni = event(label + "_a")
        notes.extend([ni, note])
        require(
            data["args"] == ["protected_e", label + "_a", "contest_b"]
            and intake["args"] == [label]
        )
        require(
            receipt["candidate"]
            == candidate["manifest"]
            == sha(private(src / "manifest.json"))
        )
        require(receipt["audit_families"] == min(receipt["negative_families"], 300))
        require(label not in log["results"])
        keys = (
            "candidate",
            "audit_families",
            "audit_members",
            "objectives",
            "negative_families",
            "manual_pairs",
            "scoring",
            "model_uses",
        )
        log["results"][label] = dict(
            receipt=data["receipt"], **{k: receipt[k] for k in keys}
        )
        slot = "additional" + str(i)
        path = slot + ".json"
        entry = dict(
            offer=json.loads((src / "manifest.json").read_bytes()),
            manifest=receipt["candidate"],
            comparison=data["receipt"],
            outcomes=receipt["counts"],
            audit_families=receipt["audit_families"],
            subset=doc["files"][path],
            retained=doc["counts"][slot].get("proof_supervision", 0),
            uses=[],
        )
        if "reference_policy" in receipt:
            from .custody.external import POLICY
            require(receipt["reference_policy"] == POLICY)
            log["results"][label]["reference_policy"] = entry["reference_policy"] = POLICY
        require(len(screen_subset.load(src, a / path, entry)) == entry["retained"])
        immutable(private(private_root / "screening2") / path, (a / path).read_bytes())
        # A failed staging attempt may require a fresh private audit label.
        # Publish the producer batch label while keeping the audit name intact.
        if number == 34 and label == "geometrymemoryrecovery88":
            require(entry["offer"]["batch_id"] == "e-screen-geometrymemoryrecovery-20261222-01")
            label = "geometrymemoryrecovery"
        require(label not in result)
        result[label] = entry
    guard()
    require(not {n["job"] for n in notes}.intersection(n["job"] for n in log["events"]))
    log["events"].extend(sorted(notes, key=lambda x: (x["start_utc"], x["job"])))
    log["selection"] = doc["counts"]
    dest = output / f"screening{number}.json"
    immutable(dest, (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode())
    exposure.write_text(json.dumps(log, indent=2, ensure_ascii=False) + "\n")
    print(aa["receipt"], sha(dest))
    for k, r in result.items():
        print(k, r["retained"], r["outcomes"], r["audit_families"])
