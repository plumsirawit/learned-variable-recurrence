"""Aggregate local module receipts. No model-facing data or grants."""

import json
from . import native87 as n
from .shards import require


def summary(root, plan, digest):
    # Only a complete receipt pair establishes coverage. In-flight file counts
    # include holds and cannot be used to qualify a module for proof replay.
    seen = sum(1 for p in root.glob("*.json") if len(p.stem) == 64)
    reports = []
    for path in sorted(root.glob("coverage-*.json")):
        receipt = json.loads(path.read_bytes())
        key = receipt["report"]
        require(path.stem == "coverage-" + key and len(key) == 64)
        report = root / ("progress-" + key + ".json")
        require(n.sha(report) == key and receipt["plan"] == digest)
        data = json.loads(report.read_bytes())
        require(all(data[k] == plan[k] for k in ("project", "token", "planned")))
        require(all(r["uses"] == [] and r["admitted"] == 0 for r in (receipt, data)))
        require(receipt["selected"] == plan["selected"])
        require(0 <= receipt["covered"] <= plan["supported"])
        require(receipt["finished"] == data["finished"])
        require(n.sha(root / ("holds-" + data["holds"] + ".json")) == data["holds"])
        if data["finished"]:
            require(n.sha(root / "inventory.json") == data["verified"])
            require(data["matched"] + sum(data["failures"].values()) == data["planned"])
        reports.append(dict(report=key, coverage=n.sha(path), covered=receipt["covered"],
                            matched=data["matched"], reused=data["reused"],
                            failures=data["failures"], finished=data["finished"]))
    return dict(module_receipts=seen, planned=plan["planned"], supported=plan["supported"],
                selected=plan["selected"], reports=reports)


def observe(lane):
    plan = n.spec(lane)
    return summary(n.PRIVATE / ("verified87-" + plan["token"]), plan, n.PLANS[lane][2])
