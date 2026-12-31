"""Private, positive-only sample for the authorized producer. Never enumerate reserves."""

import json
from pathlib import Path
import sys

from .f2_bpe import records
from .f2_scan import F, read
from .frontier import MANIFEST, inputs, check, digest
from .f2_data import evidence
from .corpus import sha


def sample():
    check()
    parents = F / "formal/parents.jsonl"
    if sha(parents) != evidence("records")["parents"]:
        raise ValueError("parent drift")
    allowed = {
        r["uid"]
        for r in map(json.loads, (F / "controls.jsonl").read_text().splitlines())
        if r["action"] is None
        and r["accepted"]
        and len(r["checks"]) == 2
        and all(c["accepted"] and c["status"] == "clean" for c in r["checks"])
    }
    if len(allowed) != 64:
        raise ValueError("cold cohort drift")
    selected = {
        uid: (x, y)
        for k, uid, x, y in records()
        if k == "whole" and uid in allowed and digest(x + y) == uid
    }
    paths = {
        path: oid
        for uid, role, path, oid, _ in map(json.loads, parents.read_text().splitlines())
        if uid in selected and role == "sft"
    }
    pins = inputs(MANIFEST)
    found = []
    for j, (path, oid, _) in enumerate(pins):
        if paths.get(path) != oid:
            continue
        doc = read(F / "input" / f"{j:04}.json", pins)
        for r in doc["decls"]:
            if r["id"] not in selected:
                continue
            x, y = selected[r["id"]]
            if x != r["head"] or y != r["body"]:
                raise ValueError("span mismatch")
            found.append(
                dict(
                    path=path,
                    blob=oid,
                    line=r["line"],
                    declaration_sha256=r["id"],
                    header_sha256=digest(x),
                    body_sha256=digest(y),
                    length_utf8=len((x + y).encode()),
                )
            )
    if len(found) != len(selected) or not found:
        raise ValueError("selection drift")
    return dict(
        schema="d2-positive/1",
        mathlib="0c200c9b54fe785fbaeea52be8f47c60245788bc",
        scope="existing_d2_supervised_only",
        parents=found,
    )


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    with dest.open("x") as out:
        obj = sample()
        json.dump(obj, out, sort_keys=True, separators=(",", ":"))
    print(json.dumps(dict(rows=len(obj["parents"]), digest=sha(dest), bytes=dest.stat().st_size)))
