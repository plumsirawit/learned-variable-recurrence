"""Document-specific disposition of remaining false positives on assigned Mathlib spans."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys

from . import project_check, qualified
from .corpus import sha
from .f2_scan import F
from .frontier import digest, W
from .night import active, OUT
from .notice_triage import files
from .release import stamp
from .release_audit import LICENSE, REV, write
from .replay import runtime, prefix, run, accepted

# Against the immutable attribution and assignment maps in notice_triage.
# Review reasons apply to the exact file at this revision only.
REVIEW = {
    "mathlib_api_discussion": (126, 1011, 3119),
    "compiler_issue_or_change": (653, 1027, 1127, 1166, 1910, 2038, 2589, 3372),
    "mathematical_consequence": (988, 1373, 1981, 2899, 3009, 3159),
    "project_planning_reference": (2609,),
}


def extra():
    active()
    runtime()
    if (
        sha(W / "runtime/LICENSE") != LICENSE
        or sha(W / "runtime/lakefile.lean") != project_check.PROJECT
    ):
        raise ValueError("project")
    allowed = {i: reason for reason, ids in REVIEW.items() for i in ids}
    if len(allowed) != 18:
        raise ValueError("scope")
    with (F / "formal/parents.jsonl").open() as f:
        assignments = list(map(json.loads, f))
    for i, doc, meta, nd, ns in files():
        if i not in allowed:
            continue
        if (
            meta["revision"] != REV
            or meta["grant"] != LICENSE
            or meta["reason"] != "origin_review"
            or sha(F / "parsed" / f"{i:04}.json") != meta["parser"]
            or (ns and sha(F / "cert" / f"{i:04}.json") != meta["replay"])
        ):
            raise ValueError("evidence")
        path = doc["path"]
        members = {
            u: dict(path=p, role=r, oid=o, source=u, family=family)
            for u, r, p, o, family in assignments
            if p == path
        }
        if len(members) != nd + ns or any(
            r["oid"] != meta["oid"] or r["role"] != doc["group"] for r in members.values()
        ):
            raise ValueError("assignment")
        yield i, doc, dict(meta, decision="GREEN", prior="YELLOW", review=allowed.pop(i)), members
    if allowed:
        raise ValueError("missing")


def inspect(data):
    lines, r, target = data
    u = r["id"]
    results = []
    for fresh in (False, True):
        full, name = prefix(lines, r, new=fresh, preserve=True)
        src = full.removesuffix("#print axioms " + name + "\n")
        if src == full or not src.endswith("\n"):
            raise ValueError("request")
        status, found = qualified.inspect(src, {len(src.encode()) - 1: dict(name=name, id=u)})
        code, log = run(full)
        expected = target["name"] + name[len(r["name"]) :]
        if status != "ok" or len(found) != 1:
            reason = status if status != "ok" else "unverified"
        elif found[0]["name"] != expected:
            reason = "name"
        elif any(found[0][k] != target[k] for k in ("target", "axioms", "prior")):
            reason = "changed"
        elif code["status"] != "clean" or not accepted(log, name):
            reason = "cli"
        else:
            reason = "ok"
        results.append(
            dict(source=digest(full), typed=stamp(found), cli=code["log"], reason=reason)
        )
    return dict(
        parent=u,
        checks=results,
        status=next((r["reason"] for r in results if r["reason"] != "ok"), "ok"),
    )


def main(label):
    if label not in {"more5a", "more5b", "more5c"}:
        raise ValueError("label")
    folder = OUT / label
    folder.mkdir(mode=0o700)
    tasks = []
    counts = Counter()
    types = {}
    notes = {}
    parents = {}
    for i, doc, note, members in extra():
        active()
        rows = [r for r in doc["decls"] if r["id"] in members]
        if rows:
            profile = project_check.audit((doc["path"], (i, doc["raw"], rows)))
            if profile["status"] != "ok" or {r["id"] for r in rows} != {
                r["parent"] for r in profile["found"]
            }:
                raise ValueError("canonical")
            types.update({r["parent"]: r for r in profile["found"]})
        if doc["group"] == "sft":
            if len(rows) != len(members):
                raise ValueError("body")
            lines = doc["raw"].splitlines(True)
            tasks.extend((lines, r, types[r["id"]]) for r in rows)
        counts[doc["group"]] += len(members)
        notes[doc["path"]] = note
        parents.update(members)
    print("project", counts, len(types), flush=True)
    with ThreadPoolExecutor(6) as pool:
        checks = list(pool.map(inspect, tasks))
    result = dict(
        code=sha(Path(__file__)),
        project=project_check.BUILD,
        probe=qualified.BUILD,
        sources=write(folder / "notices.json", notes),
        register=write(folder / "parents.json", parents),
        project_targets=write(folder / "targets.json", types),
        proofs=write(folder / "checks.json", checks),
        coverage=counts,
        files=len(notes),
        typed=len(types),
        checks=Counter(r["status"] for r in checks),
        training_authorization=False,
        release_approved=False,
    )
    write(folder / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
