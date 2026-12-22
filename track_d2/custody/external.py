"""Allow ordinary references only for individually attested external projections."""
from pathlib import Path
import json

POLICY = "external-mathlib-reference/1"
INDEX = "41a7ca60df2a9d21fa29ca1f8c008995f989419cd9ae6b199af5360c83eec86e"
AMENDMENT = "0f147fc9e92cfaa4240de138a684177d7c4b2e88a723c9b42adb30d00d9de74a"


def targets(cand, rows, index, approved):
    # Unregistered inputs, including all prior populations, keep their old rule.
    if cand["manifest"] not in approved:
        return rows, {}
    if (index != INDEX or cand.get("source_revisions") != approved[cand["manifest"]]
            or cand.get("loader") != "69f33021363ef1105bec540a25009e03149f9e3dcd14da8ec0644b0151b07b98"
            or not rows or any(r["role"] != "proof_supervision" or not r["names"] for r in rows)):
        raise ValueError("unverified reference scope")
    return [dict(r, names=r["names"][:1]) for r in rows], {"reference_policy": POLICY}


def amendments(root, digest):
    if digest(root/"receipt.json") != AMENDMENT:
        raise ValueError("unverified supplement")
    rec = json.loads((root/"receipt.json").read_bytes())
    if rec["policy"] != POLICY:
        raise ValueError("policy")
    pending = {}
    for i in range(8):
        path = root / f"positive{i}.json"
        if digest(path) != rec["files"][path.name]:
            raise ValueError("supplement")
        data = json.loads(path.read_bytes())
        for row in data["rows"]:
            pending[tuple(row)] = data["manifest"]
    if len(pending) != sum(rec["retained"].values()):
        raise ValueError("supplement count")
    return pending
