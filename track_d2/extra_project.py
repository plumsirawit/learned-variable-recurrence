"""Check additional approved training sources under the current project profile."""

import json
from pathlib import Path
import sys
from . import project_check
from .amended import load
from .corpus import sha
from .f2_data import evidence
from .f2_scan import F, read
from .frontier import inputs, MANIFEST, digest, W
from .night import BASE, OUT, active
from .release_audit import assessment, REV, LICENSE, write
from .replay import runtime

# The third document references a compiler issue and links a mathematical
# explanation in a doc comment. No linked material is an input to this graph.
REVIEW = {
    823: "retain_upstream_credit",
    2301: "retain_corporate_notice",
    2976: "compiler_issue_and_math_citations_in_comments",
}


def documents():
    active()
    runtime()
    if (
        sha(BASE / "attribution.json") != evidence("rights")["register"]
        or sha(F / "formal/parents.jsonl") != evidence("records")["parents"]
        or sha(W / "runtime/LICENSE") != LICENSE
        or sha(W / "runtime/lakefile.lean") != project_check.PROJECT
        or digest(project_check.project()) != project_check.SRC
    ):
        raise ValueError("pin")
    reg = load(BASE / "attribution.json")
    pins = inputs(MANIFEST)
    with (F / "formal/parents.jsonl").open() as f:
        parents = list(map(json.loads, f))
    for j, why in REVIEW.items():
        path, oid, _ = pins[j]
        m = reg[path]
        d = read(F / "input" / f"{j:04}.json", pins)
        text = d["raw"]
        status, reason, note = assessment(text)
        if (
            status != ("YELLOW" if j == 2976 else "GREEN")
            or note != m["notice"]
            or reason != m["reason"]
            or m["revision"] != REV
            or not note
            or m["grant"] != LICENSE
            or m["source_sha256"] != digest(text)
            or d["group"] != "dense"
            or oid != m["oid"]
            or sha(F / "parsed" / f"{j:04}.json") != m["parser"]
        ):
            raise ValueError("terms")
        assigned = {
            u: dict(path=p, role=r, oid=o, source=u, family=f)
            for u, r, p, o, f in parents
            if p == path
        }
        if any(t["role"] != "dense" or t["oid"] != oid for t in assigned.values()):
            raise ValueError("role")
        yield j, path, d, assigned, dict(m, decision="GREEN", previous=status, review=why)


def run(label):
    if label not in {"extra5a", "extra5b"}:
        raise ValueError("scope")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    found = {}
    counts = []
    for j, path, d, parents, _ in documents():
        rs = [r for r in d["decls"] if r["id"] in parents]
        if rs:
            res = project_check.audit((path, (j, d["raw"], rs)))
            if res["status"] != "ok" or {r["parent"] for r in res["found"]} != {
                r["id"] for r in rs
            }:
                raise ValueError("project")
            found.update({r["parent"]: r["target"] for r in res["found"]})
        counts.append([len(parents), len(rs)])
    if len(found) != 69 or sum(a for a, b in counts) != 76:
        raise ValueError("coverage")
    receipt = dict(
        code=sha(Path(__file__)),
        probe=project_check.BUILD,
        targets=write(dest / "targets.json", found),
        dense_theorems=len(found),
        definitions=7,
        files=len(counts),
        training_authorization=False,
        release_approved=False,
    )
    write(dest / "receipt.json", receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
