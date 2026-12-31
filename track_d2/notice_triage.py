"""Inventory ambiguous headers without changing a single use or decision."""

from collections import Counter
import json
from pathlib import Path
import sys
from .corpus import sha
from .f2_data import evidence
from .f2_scan import F, read
from .frontier import MANIFEST, inputs, digest
from .night import BASE, active
from .release_audit import REVIEW, assessment, write


def files():
    active()
    register = BASE / "attribution.json"
    parents = F / "formal/parents.jsonl"
    if (
        sha(register) != evidence("rights")["register"]
        or sha(parents) != evidence("records")["parents"]
    ):
        raise ValueError("provenance drift")
    old = json.loads(register.read_bytes())
    n = Counter()
    for _, role, p, o, _ in map(json.loads, parents.read_text().splitlines()):
        if old[p]["oid"] != o:
            raise ValueError("parent file")
        n[p, role] += 1
    pins = inputs(MANIFEST)
    for j, (path, oid, _) in enumerate(pins):
        if path not in old or old[path]["decision"] != "YELLOW":
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        raw = doc["raw"]
        color, why, note = assessment(raw)
        meta = old[path]
        if (color, why, note, oid, digest(raw)) != tuple(
            meta[k] for k in ["decision", "reason", "notice", "oid", "source_sha256"]
        ):
            raise ValueError("review drift")
        yield j, doc, meta, n[path, "dense"], n[path, "sft"]


def triage(output):
    log = []
    for j, doc, meta, d, s in files():
        lines = doc["raw"].splitlines()
        hits = [
            (i, " ".join(lines[max(0, i - 2) : i + 2]))
            for i, line in enumerate(lines)
            if REVIEW.search(line)
            or (meta["reason"] == "extra_notice" and "copyright" in line.lower())
        ]
        log.append(
            dict(
                j=j,
                oid=meta["oid"],
                path=doc["path"],
                dense=d,
                sft=s,
                hits=hits,
                reason=meta["reason"],
                decision="YELLOW",
                uses=[],
            )
        )
    if len(log) != 129 or sum(item["dense"] + item["sft"] for item in log) != 3385:
        raise ValueError("incomplete")
    print(json.dumps(dict(log=write(output, log), files=len(log), uses=[])))


if __name__ == "__main__":
    triage(Path(sys.argv[1]))
