"""One immutable amendment to eight external projections. No automatic role grants."""
from pathlib import Path
import json
import os
import re
import sys
from .custody.reuse import PRIOR, POSITIONS, POLICY
from .custody_run import Z, private, run
from .h9_audit import sources
from .native87 import guard, sha, PRIVATE
from .cpu_budget import reserve, REPORTS
from .selection_register import event
from .shards import require


def prior_mounts(label):
    guard()
    require(re.fullmatch("h9reuse[0-9]+", label))
    kernel = private(Z / "build/overlap.so")
    require(sha(kernel) == "14d872dcc581cf2c9c0e1707fdcbb63752648349d2dc932d7d62c2a09b611ecf")
    positions = private(Z / "accepted/h9refs1")
    require(sha(positions) == POSITIONS)
    root, job, prior, note = event("ninety_a")
    require(note["audit"] == "e099f38e97e36d89211c8dd19d670210fd0c4c714096d81e8026d4675c827525")
    require(job["receipt"] == PRIOR and len(job["args"]) == 114)
    require(sorted(job["args"][-8:]) == sources())
    mounts = [(kernel, "/kernel.so"), (positions, "/positions"),
              (private(root / "receipt.json"), "/prior/receipt.json")]
    for i, name in enumerate(job["args"]):
        tag = ["base","init","range"][i] if i < 3 else f"additional{i-3}"
        subset = private(root / (tag + ".json"))
        require(sha(subset) == prior["files"][subset.name])
        comparison = private(Z / "work" / name / "receipt.json")
        rec = json.loads(private(Z / "audit" / (name+".end")).read_bytes())
        require(rec["task"] == "compare" and not rec["exit"] and rec["receipt"] == sha(comparison))
        folder = private(Z / "work" / rec["args"][1])
        mounts.extend([(subset, "/prior/" + subset.name),
                       (comparison, f"/prior/{i}/comparison"),
                       (private(folder / "receipt.json"), f"/prior/{i}/input"),
                       (private(folder / "members"), f"/prior/{i}/members")])
    return mounts


if __name__ == "__main__":
    os.umask(0o077)
    label, = sys.argv[1:]
    require(re.fullmatch("h9reuse[0-9]+", label))
    with reserve("eo_" + label, 310, 2):
        run("reuse", label, *sources())
        guard()
        _, job, receipt, _ = event(label)
        require(receipt["prior"] == PRIOR and receipt["policy"] == POLICY)
        print({k:receipt[k] for k in ("priority","counts","retained","audit_families","audit_members")})
        print(job["receipt"])
