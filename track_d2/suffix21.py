"""Read-only reconciliation and bounded first-step-conditioned proof search on screened parents."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

from tokenizers import Tokenizer

from . import production as q, alternative_audit as audit
from .f2_data import formal
from .shards import require

PIN = "3dbb09790e430cc72e46a77d6e505c4bff7ea8ca60739cde84bd32c235537641"
AUDIT = "ec96bb209f04e494897a93880cccd6ef3540bba5c3384b9923524077104aae85"
OUT = q.HOME / "suffix"
MENU = ("grind", "simp", "aesop")
N = 256


def guard():
    q.guard()
    for root in (OUT, audit.OUT):
        require(not any((root / name).exists() for name in ("STOP", "REVOKED")))


def read(path):
    return json.loads(q.private(path).read_bytes())


def ready():
    guard()
    src, dest = q.HOME / "receipt.json", audit.OUT / "receipt.json"
    require(q.sha(src) == PIN and q.sha(dest) == AUDIT)
    jobs, order, spec = q.inventory()
    spec["inherited"] = q.FIRST
    run, checked = read(src), read(dest)
    require(run["spec"] == spec and q.stamp(spec) == checked["parent"] == audit.SPEC)
    path = q.OUT / "screened_a/tokenizer.json"
    require(
        checked["rights"] == spec["rights"]
        and checked["tokenizer"] == q.sha(path)
        and checked["code"] == q.sha(Path(audit.__file__))
        and not checked["student_uses"]
        and not checked["release"]
        and checked["teacher"] is None
    )
    tok = Tokenizer.from_file(str(path))
    db = sqlite3.connect(q.private(q.HOME / "continued.sqlite").as_uri() + "?mode=ro", uri=True)
    require(json.loads(db.execute("select spec from run").fetchone()[0]) == spec)
    rows = {u: r for u, *r in db.execute("select * from done")}
    db.close()
    require(set(rows) == set(order))
    decisions = [[u, *rows[u][1:]] for u in order]
    require(decisions == read(q.HOME / "decisions.json") and q.stamp(decisions) == run["rows"])
    require(Counter(r[1] for r in rows.values()) == run["counts"])
    parts = []
    wins = Counter()
    proofs = set()
    positions = 0
    eligible = []
    _, chains = q.current_actions.traces()
    chains.update(q.current_actions.new())
    for start in range(0, len(order), q.CHUNK):
        guard()
        group = order[start : start + q.CHUNK]
        part = audit.OUT / f"part-{start:04}.json"
        parts.append(q.sha(part))
        got = read(part)
        require(got["inputs"] == q.stamp([rows[u][-1] for u in group]) and got["start"] == start)
        candidates = []
        for u in group:
            cand = audit.candidate(u, rows[u], jobs[u], tok)
            if cand:
                require(cand["distinct"] and cand["proof"] not in proofs)
                candidates.append(cand)
                proofs.add(cand["proof"])
                wins[q.SAFE[cand["action"]]] += 1
                positions += cand["answer_positions"]
            if rows[u][1] != "residual" or len(chains[u]["steps"]) < 3:
                continue
            lines, row = jobs[u]
            x, y = row["head"], row["body"]
            _, _, prefix, _ = q.actions(x, y, chains[u])[1]
            require(prefix.startswith(x) and formal(prefix))
            ref = json.loads(rows[u][0])["reference"]
            check_source((lines, row), ref)
            target = q.symbolic_report.outcome(ref)
            require(target)
            eligible.append((u, (lines, row), prefix[len(x) :], target))
        require(candidates == got["candidates"])
    require(
        parts == checked["parts"]
        and checked["counts"]
        == dict(paired=len(proofs), distinct=len(proofs), answer_positions=positions)
    )
    stats = dict(
        parts=len(parts),
        counts=run["counts"],
        wins=wins,
        positions=positions,
        eligible=len(eligible),
        audit=AUDIT,
        search=PIN,
        rights=spec["rights"],
        tokenizer=checked["tokenizer"],
    )
    require(len(eligible) >= N)
    return stats, eligible[:N], tok


def check_source(item, trial):
    require(trial["action"] is None)
    for new, c in enumerate(trial["checks"]):
        text, name = q.isolated.prefix(*item, None, bool(new), preserve=True)
        require(q.digest(text + "#check " + name + "\n") == c["source"])


def replacement(row, pre, action):
    require(action in MENU and row["body"].startswith(pre) and pre[-1:].isspace())
    body = pre + action
    require(formal(body) and formal(row["head"] + body) and row["body"].split() != body.split())
    return dict(row, body=body)


def verify(job, trials, tok):
    u, (lines, row), pre, target = job
    require(1 <= len(trials) <= len(MENU))
    for i, trial in enumerate(trials):
        alt = replacement(row, pre, MENU[i])
        check_source((lines, alt), trial)
        result = q.symbolic_report.outcome(trial)
        if result:
            require(i == len(trials) - 1 and result == target)
            ids = tok.encode(alt["body"], add_special_tokens=False).ids
            require(tok.decode(ids, skip_special_tokens=False) == alt["body"])
            return dict(
                parent=u,
                proof=q.digest(alt["head"] + alt["body"]),
                positions=len(ids),
                action=MENU[i],
            )
        if trial["status"] == "timeout":
            require(i == len(trials) - 1)
            return None
    require(len(trials) == len(MENU))
    return None


def run():
    os.umask(0o077)
    guard()
    require(len(os.sched_getaffinity(0)) <= 4 and os.environ.get("CUDA_VISIBLE_DEVICES") == "")
    OUT.mkdir(exist_ok=True)
    q.private(OUT)
    lock = (OUT / "worker.lock").open("ab")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    stats, jobs, tok = ready()
    spec = dict(
        stats,
        code=q.sha(Path(__file__)),
        order=q.stamp([u for u, *_ in jobs]),
        limit=N,
        menu=list(MENU),
        deadline=q.END,
        student_uses=[],
        teacher=None,
        release=False,
    )
    link = audit.publish(OUT / "spec.json", spec)
    if not (OUT / "receipt.json").exists():
        q.isolated.controls()

    def one(job):
        guard()
        u, (lines, row), pre, target = job
        file = OUT / (u + ".json")
        if not file.exists():
            trials = []
            for a in MENU:
                guard()
                alt = replacement(row, pre, a)
                saved = OUT / (u + "-" + a + ".json")
                if not saved.exists():
                    trial = q.isolated.paired((lines, alt), None, time.monotonic() + 30, target)
                    q.atomic(saved, dict(spec=link, parent=u, action=a, trial=trial))
                record = read(saved)
                require(
                    record["spec"] == link and record["parent"] == u and record["action"] == a
                )
                trial = record["trial"]
                trials.append(trial)
                if trial["status"] in ("pass", "timeout"):
                    break
            guard()
            verify(job, trials, tok)
            q.atomic(file, dict(spec=link, parent=u, trials=trials))
        rec = read(file)
        require(rec["spec"] == link and rec["parent"] == u)
        for a, t in zip(MENU, rec["trials"]):
            require(
                read(OUT / (u + "-" + a + ".json"))
                == dict(spec=link, parent=u, action=a, trial=t)
            )
        win = verify(job, rec["trials"], tok)
        return q.sha(file), win, [t["status"] for t in rec["trials"]]

    parts = []
    successes = []
    counts = Counter()
    with ThreadPoolExecutor(4) as pool:
        for pin, win, results in pool.map(one, jobs):
            guard()
            parts.append(pin)
            if win:
                successes.append(win)
            counts.update(results)
            q.atomic(
                OUT / "status.json",
                dict(
                    checked=len(parts), wins=len(successes), attempts=counts, updated=time.time()
                ),
            )
    guard()
    require(len(parts) == N and len({w["proof"] for w in successes}) == len(successes))
    audit.publish(
        OUT / "receipt.json",
        dict(spec=link, parts=parts, wins=successes, attempts=counts, uses=[], release=False),
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    elif sys.argv[1:] == ["check"]:
        print(json.dumps(ready()[0]))
    else:
        raise ValueError("stage")
