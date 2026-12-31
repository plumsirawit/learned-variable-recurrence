"""Validate two offline amendments and export only additional candidate bindings."""
import json
import os
from pathlib import Path
import re
import sys
from .cpu_budget import reserve, REPORTS
from .custody.reuse import PRIOR, POSITIONS, POLICY
from .custody_run import private, Z
from .custody_return import immutable
from .h9_audit import PINS, sources
from .selection_register import event
from .native87 import guard, sha, PRIVATE
from .shards import require


def materialize(a, b):
    from track_e import screen_subset
    code = PRIVATE.parent / "lvr-track-e"
    require(Path(screen_subset.__file__).resolve() == code / "track_e/screen_subset.py")
    guard()
    labels = sources()
    require(a != b and all(re.fullmatch("h9reuse[0-9]+", n) for n in (a,b)))
    root, job, doc, na = event(a)
    copy, repeat, other, nb = event(b)
    require(job["task"] == repeat["task"] == "reuse")
    require(job["args"] == repeat["args"] == labels)
    require(job["receipt"] == repeat["receipt"] and doc == other)
    require(job["code"] == repeat["code"] and job["host"] == repeat["host"])
    require(doc["policy"] == POLICY and doc["prior"] == PRIOR and doc["positions"] == POSITIONS)
    require(not any(doc[k] for k in ("manual_pairs", "model_uses", "scoring",
                                     "training_authorization", "admitted")))
    for file, digest in doc["files"].items():
        require(sha(private(root / file)) == sha(private(copy / file)) == digest)
    require(doc["counts"]["target_overlap"] == 2 and sum(doc["priority"].values()) == 4561)
    require(sum(doc["counts"].values()) == 10789)
    current = code / "reports/track_e"
    lookup = {}
    for i, pin in enumerate(PINS, 33):
        reg = current / f"screening{i}.json"
        require(sha(reg) == pin)
        for label, item in json.loads(reg.read_bytes()).items():
            lookup[item["comparison"]] = (label, item)
    require(len(lookup) == 8)
    out = PRIVATE / "screening-reuse1"
    out.mkdir(mode=0o700, exist_ok=True)
    private(out)
    releases = {}
    count = 0
    types = set()
    for i, (name, parent) in enumerate(zip(labels, doc["parents"], strict=True)):
        guard()
        label, original = lookup.pop(parent)
        src = private(Z / "accepted" / name.removesuffix("_result"))
        path = root / f"positive{i}.json"
        records = json.loads(path.read_bytes())
        entry = dict(offer=original["offer"], manifest=original["manifest"],
                     subset=doc["files"][path.name], comparison=doc["files"]["dispositions"],
                     retained=len(records["rows"]))
        selected = screen_subset.load(src, path, entry)
        require(len(selected) == entry["retained"])
        for row in screen_subset.validate(entry["offer"], (src/"screen.jsonl.gz").read_bytes()):
            if row["handle"] in selected:
                require(row["structural"] not in types)
                types.add(row["structural"])
        count += len(selected)
        immutable(out / (label+".json"), path.read_bytes())
        releases[label] = dict(manifest=entry["manifest"], parent=parent,
                               subset=entry["subset"], uses=[])
    require(not lookup and count == len(types) == sum(doc["retained"].values()))
    guard()
    digest = job["receipt"]
    register = dict(policy=POLICY, receipt=digest, comparison=doc["files"]["dispositions"],
                    additional_only=True, admitted=0, uses=[], offers=releases)
    exposure = dict(policy=POLICY, events=[na,nb], receipt=digest,
                    prior=PRIOR, additional_structural=count, audit_families=doc["audit_families"],
                    audit_members=doc["audit_members"], admitted=0, uses=[], scoring=False,
                    training_authorization=False, manual_pairs=0)
    def store(path, obj):
        immutable(path, (json.dumps(obj, sort_keys=True, indent=2)+"\n").encode())
    store(current / "screening_reuse1.json", register)
    store(REPORTS / "e_opt/reuse1.json", exposure)
    print("new distinct candidates", count, "register", sha(current / "screening_reuse1.json"))


if __name__ == "__main__":
    os.umask(0o077)
    a,b,n = sys.argv[1:]
    require(n.isdigit())
    with reserve("eo_h9return"+n, 160, 2):
        materialize(a,b)
