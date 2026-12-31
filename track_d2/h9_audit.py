"""Fixed, offline H9 aggregate inspection of the already recorded waves 33–36."""
import json
import os
import sys
from pathlib import Path
from .cpu_budget import REPORTS, reserve
from .native87 import guard, sha, PRIVATE
from .custody_run import Z, private, run
from .shards import require

PINS = (
    "8c5400a5bd5558682e6cf3fbc43ef43bf867750a94663a3288342bc0e37874d9",
    "d235f5b668aeadabcdd7e9981cbf8828178edade078f1ca082246dbfe62f8a1c",
    "8325a8fca99a8e239b89bdfeaa47677171a9207ab3c7d60b86d9ba807d4bfb8b",
    "ccb954cbb69ae5e01f0be855216ec8448ba18d76dcb3063b4ab29349bf56e645",
)


def sources():
    guard()
    log = json.loads((REPORTS / "exposure2.json").read_bytes())
    approved = {e["job"]: e["audit"] for e in log["events"] if e["task"] == "compare"}
    inputs = {}
    for i, digest in enumerate(PINS, 33):
        path = PRIVATE.parent / "lvr-track-e/reports/track_e" / f"screening{i}.json"
        require(sha(path) == digest)
        for item in json.loads(path.read_bytes()).values():
            inputs[item["comparison"]] = item["manifest"]
    require(len(inputs) == 8)
    labels = []
    for label, data in log["results"].items():
        if data["receipt"] not in inputs:
            continue
        name = label + "_result"
        audit = private(Z / "audit" / (name + ".end"))
        require(sha(audit) == approved[name])
        event = json.loads(audit.read_bytes())
        require(event["receipt"] == data["receipt"] and data["candidate"] == inputs[event["receipt"]])
        require(not event["manual_pairs"] and not event["student"] and not event["scoring"])
        labels.append(name)
    require(len(set(labels)) == len(labels) == 8)
    return sorted(labels)


def main():
    os.umask(0o077)
    label, = sys.argv[1:]
    require(label.startswith("h9audit") and label[7:].isdigit())
    with reserve("eo_" + label, 118, 2):
        labels = sources()
        run("h9", label, *labels)
        guard()
        event = json.loads(private(Z / "audit" / (label + ".end")).read_bytes())
        receipt = private(Z / "work" / label / "receipt.json")
        require(event["exit"] == 0 and event["receipt"] == sha(receipt))
        out = json.loads(receipt.read_bytes())
        require(out["counts"] == {"screen_negative": 1049, "target_overlap": 2, "hold": 9738})
        print(json.dumps(out["aggregate"], sort_keys=True))


if __name__ == "__main__":
    main()
