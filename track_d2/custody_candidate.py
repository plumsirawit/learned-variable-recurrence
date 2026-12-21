"""Create an immutable candidate-only projection of v6 theorem assignments."""

from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from . import extra_project, extension5, project_check
from .custody.features import CHILDREN
import json
import os
from .custody.features import encode, features, h, finish
from .current_actions import source
from .corpus import sha
from .night import active, OUT
from .custody_run import Z, private
from .value_verify import CURRENT

PIN = "9ef5612aacad644f47cff99e953afed2590b53ce2155284d54cba120d3bff95f"


def project(line):
    uid, tokens, ty, _ = json.loads(line)
    if not tokens:
        return uid, None
    f = features(tokens, ty)
    names = set()

    def visit(node):
        if node[0] == "const":
            parts = []
            nm = node[1]
            while nm:
                nm, part = nm
                parts.append(str(part))
            names.add(h(".".join(reversed(parts))))
        for i in CHILDREN[node[0]]:
            visit(node[i])

    visit(ty[1])
    f["names"] = names
    return uid, f


def prior():
    p = OUT / "project_all/audit.jsonl"
    if sha(p) != "61ce4a179c12a42dbaf4fcecbffbe7628978810108b12a306fc9d2db89c4039e":
        raise ValueError("baseline")
    with p.open("rb") as fp:
        records = {v["parent"]: v for r in map(json.loads, fp) for v in r["found"]}
    jobs = []
    for i, d, _, ids in [
        *((i, d, n, t) for i, _, d, t, n in extra_project.documents()),
        *extension5.extra(),
    ]:
        rs = [r for r in d["decls"] if r["id"] in ids]
        if rs:
            jobs.append((d["path"], (i, d["raw"], rs)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(project_check.audit, jobs):
            if r["status"] != "ok" or len(r["found"]) != r["requested"]:
                raise ValueError("supplement")
            for rec in r["found"]:
                records[rec["parent"]] = rec
    return records


def run():
    os.umask(0o077)
    active()
    assigned, _, _ = source()
    rows = OUT / "value_all/rows.jsonl"
    if sha(rows) != PIN:
        raise ValueError("syntax")
    with (OUT / "syntax_a/direct.jsonl").open("rb") as fp:
        wanted = {u: k for k, u, _, _ in map(json.loads, fp) if k in {"source", "whole"}}
    if len(wanted) != 47323 or not wanted.keys() <= assigned.keys():
        raise ValueError("census")
    records = prior()
    dest = private(Z / "accepted") / "v6links"
    dest.mkdir()
    os.chdir(dest)
    roster = []
    with Pool(7) as pool, rows.open("rb") as fp, open("projected", "xb") as out:
        for j, (uid, f) in enumerate(pool.imap(project, fp, chunksize=24)):
            if j % 256 == 0:
                active()
            if uid not in wanted:
                continue
            k = wanted.pop(uid)
            a = assigned[uid]
            v = records[uid]
            if f["type"][0] != v["target"]:
                raise ValueError("target")
            f["names"] = sorted(f["names"] | {h(v["name"])} | {h(n) for n, _ in v["prior"]})
            r = dict(
                handle=h(["v6", uid]),
                family=f["type"][0],
                role="proof_supervision" if k == "whole" else "formal_lm",
                binding=h([CURRENT, uid, a, k, f]),
                **f
            )
            roster.append([r["handle"], r["binding"], r["family"], r["role"]])
            out.write(encode(r) + b"\n")
    if wanted:
        raise ValueError("incomplete")
    finish(
        dict(
            schema="v6-assignments",
            manifest=CURRENT,
            members=len(roster),
            syntax=PIN,
            binding=h(roster),
            uses=[],
        ),
        ["projected"],
    )


if __name__ == "__main__":
    run()
