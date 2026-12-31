"""One teacher pilot on screened v7 training heads. Only fixed actions reach Lean."""

from collections import Counter
import json
import os
import sqlite3
import sys
import time

from . import production as q
from .f2_data import formal
from .teacher_files import WORK, META, REV
from .shards import require

INPUT = WORK / "pilot.json"
MENU = q.SAFE + (
    "simp_all",
    "norm_num",
    "linarith",
    "nlinarith",
    "norm_cast",
    "ring_nf",
    "tauto",
    "decide",
    "contradiction",
    "constructor",
    "ext",
    "funext",
    "intro",
    "intros",
    "subst_vars",
    "split",
    "push_neg",
    "by_contra",
    "congr",
    "simp at *",
    "all_goals simp",
    "all_goals aesop",
    "all_goals grind",
)


def cohort():
    q.guard()
    jobs, order, spec = q.inventory()
    spec = q.original(spec)
    require(q.stamp(spec) == "f81a97ff92c8c7f40cd19aab633bb26dfd9f58391c31512d89ebcb0ddb80aaa5")
    db = sqlite3.connect((q.HOME / "first.sqlite").as_uri() + "?mode=ro", uri=True)
    require(json.loads(db.execute("select spec from run where id=1").fetchone()[0]) == spec)
    targets = {}
    for uid in order[:64]:
        raw, outcome, checksum = db.execute(
            "select result,outcome,checksum from done where uid=?", (uid,)
        ).fetchone()
        obj = json.loads(raw)
        require(
            q.digest(raw) == checksum and uid == obj["parent"] and q.disposition(obj) == outcome
        )
        head = jobs[uid][1]["head"]
        if outcome == "residual" and formal(head) and len(head) < 1400 and "<|" not in head:
            targets[uid] = q.symbolic_report.outcome(obj["reference"])
        if len(targets) == 32:
            break
    require(len(targets) == 32)
    return (
        jobs,
        targets,
        dict(
            rows=[[u, jobs[u][1]["head"]] for u in targets],
            menu=list(MENU),
            parent=q.stamp(spec),
            model=REV,
            metadata=META,
            student_uses=[],
            release=False,
        ),
    )


def menu_ids(text):
    lines = text.splitlines()
    if lines and lines[-1].strip() == "```":
        lines.pop()
    if 1 <= len(lines) <= 4 and all(s.strip() in MENU for s in lines):
        return [MENU.index(s.strip()) for s in lines]
    return []


def verify():
    jobs, targets, data = cohort()
    require(json.loads(INPUT.read_bytes()) == data)
    from .teacher_pilot import binding, BATCH

    spec = binding()
    q.isolated.controls()
    out = []
    for i in range(0, len(targets), BATCH):
        p = WORK / f"generation-{i}.json"
        x = json.loads(q.private(p).read_bytes())
        require(spec == x["spec"])
        for u, attempt in zip(list(targets)[i : i + BATCH], x["answers"], strict=True):
            q.guard()
            ids = menu_ids(attempt)
            r = dict(uid=u, parent=q.sha(p), actions=ids, status="outside_menu")
            if ids and len(ids) == 1 and MENU[ids[0]] in q.SAFE:
                r.update(status="repeated")
            elif ids:
                lines, row = jobs[u]
                body = " by\n  " + "\n  ".join(MENU[j] for j in ids)
                require(formal(body))
                result = q.isolated.paired(
                    (lines, dict(row, body=body)), None, time.monotonic() + 45, targets[u]
                )
                target = q.symbolic_report.outcome(result)
                require(not target or target == targets[u])
                r.update(status=result["status"], result=result)
            out.append(r)
    counts = Counter(r["status"] for r in out)
    q.atomic(WORK / "verification.json", dict(spec=spec, rows=out, counts=counts, uses=[]))
    print(counts, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    q.private(WORK)
    if sys.argv[1:] == ["prepare"]:
        _, _, data = cohort()
        if not INPUT.exists():
            q.atomic(INPUT, data)
        require(json.loads(INPUT.read_bytes()) == data)
        print(q.sha(INPUT))
    elif sys.argv[1:] == ["verify"]:
        verify()
    else:
        raise ValueError("stage")
