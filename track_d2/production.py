"""Bounded CPU queue for v7 training-parent controls and alternative proof candidates."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

from . import current_actions, isolated, screened_verify, symbolic_report
from .corpus import sha
from .custody_run import active, private, ROOT
from .f2_scan import F, read
from .frontier import digest, inputs, MANIFEST, split
from .night import OUT
from .projection import actions
from .release import stamp
from .replay import SAFE, runtime
from .shards import require

HOME = ROOT / "queue21"
END = dt.datetime.fromisoformat("2026-12-21T21:40:00+00:00").timestamp()
WORKERS = 8
CHUNK = 64
FIRST = "ad6163f540b39ce92d9b63a69138019f8778325ae9882a954686293442ac45dd"


def original(spec):
    return dict(spec, code="aec804a06108c99ae58a646f70b1c904a4e1c12dece9fdf685c0137df9c763b5")


def guard():
    active()
    isolated.active()
    if time.time() >= END or any(
        (p / k).exists()
        for p in (HOME, OUT / "screened_a", ROOT.parent / "lvr-e-private")
        for k in ("STOP", "REVOKED")
    ):
        raise RuntimeError("queue stopped")


def inventory():
    guard()
    runtime()
    base = OUT / "screened_a"
    _, m = screened_verify.confirm(base)
    report = Path(__file__).resolve().parents[1] / "reports/track_d2/night"
    link, old = current_actions.traces()
    require(link == json.loads((report / "actions5.json").read_bytes())["chain"])
    require(
        sha(OUT / "syntax_trace_c/receipt.json")
        == json.loads((report / "actions6.json").read_bytes())["extra"]
    )
    old.update(current_actions.new())
    prior = set()
    for folder, pin in zip(
        ["iso_pilot", "iso_rest"],
        json.loads((report / "symbolic.json").read_bytes())["receipts"],
        strict=True,
    ):
        d = OUT / folder
        require(
            sha(d / "receipt.json") == pin
            and sha(d / "rows.jsonl") == json.loads((d / "receipt.json").read_bytes())["rows"]
        )
        with (d / "rows.jsonl").open() as f:
            prior.update(x["parent"] for x in map(json.loads, f))
    require(len(prior) == 512)
    wanted = {}
    with (base / "direct.jsonl").open() as f:
        for k, u, x, y in map(json.loads, f):
            if k != "whole" or u not in old or len(old[u]["steps"]) < 2:
                continue
            actions(x, y, old[u])
            wanted[u] = (x, y)
    require(len(wanted) == 2695)
    overlap = len(prior & wanted.keys())
    jobs = {}
    pins = inputs(MANIFEST)
    for i, (path, oid, _) in enumerate(pins):
        if split(path) != "sft":
            continue
        if i % 50 == 0:
            guard()
        d = read(F / "input" / f"{i:04}.json", pins)
        lines = d["raw"].splitlines(True)
        for r in d["decls"]:
            u = r["id"]
            if u not in wanted or u in prior:
                continue
            x, y = wanted[u]
            require(u not in jobs and digest(x + y) == u and x + y == r["head"] + r["body"])
            require(x.endswith(":=") and d["group"] == "sft")
            jobs[u] = (lines, dict(r, head=x, body=y))
    require(len(jobs) + overlap == len(wanted))
    order = sorted(jobs, key=lambda u: stamp(["v7-symbolic-1", u]))
    spec = dict(
        snapshot=screened_verify.CURRENT,
        rights=m["rights"],
        order=stamp(order),
        total=len(order),
        prior_excluded=overlap,
        actions=list(SAFE),
        code=sha(Path(__file__)),
        worker=sha(Path(isolated.__file__)),
        probe=stamp(isolated.command()),
        deadline=END,
        uses=[],
        student=False,
        release=False,
        teacher=None,
    )
    return jobs, order, spec


def atomic(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("w") as f:
        json.dump(data, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def disposition(row):
    if set(row) == {"parent", "worker_error"}:
        require(row["worker_error"] == "thread_creation")
        return "worker_hold"
    ref = symbolic_report.outcome(row["reference"])
    attempts = row["attempts"]
    require(tuple(r["action"] for r in attempts) == SAFE[: len(attempts)])
    if ref is None:
        require(not attempts)
        return "reference_hold"
    for a in attempts:
        target = symbolic_report.outcome(a)
        if target:
            require(target == ref and a == attempts[-1])
            return "verified_alternative"
    if len(attempts) == len(SAFE) and not any(a["status"] == "timeout" for a in attempts):
        return "residual"
    return "incomplete"


def run_one(item):
    guard()
    try:
        result = isolated.fixture(item)
    except RuntimeError as exc:
        if not str(exc).startswith(
            "worker unavailable: libc++abi:"
        ) or "failed to create thread" not in str(exc):
            raise
        result = dict(parent=item[1]["id"], worker_error="thread_creation")
    return result, disposition(result)


def prepare(db, spec):
    db.executescript(
        """PRAGMA synchronous=FULL;
        CREATE TABLE IF NOT EXISTS run (id INTEGER PRIMARY KEY, spec TEXT);
        CREATE TABLE IF NOT EXISTS done (uid TEXT PRIMARY KEY, result TEXT, outcome TEXT, checksum TEXT);"""
    )
    raw = json.dumps(spec, sort_keys=True)
    with db:
        db.execute("insert or ignore into run values(1,?)", (raw,))
    require(db.execute("select spec from run").fetchone() == (raw,))
    done = {}
    for uid, row, outcome, checksum in db.execute("select * from done"):
        obj = json.loads(row)
        require(digest(row) == checksum and uid == obj["parent"] and disposition(obj) == outcome)
        done[uid] = outcome
    return done


def run():
    os.umask(0o077)
    guard()
    HOME.mkdir(mode=0o700, exist_ok=True)
    private(HOME)
    lock = (HOME / "worker.lock").open("ab")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    require(
        len(os.sched_getaffinity(0)) <= WORKERS and os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    )
    start = time.time()
    jobs, order, spec = inventory()
    first = private(HOME / "first.sqlite")
    require(sha(first) == FIRST)
    old = sqlite3.connect(first.as_uri() + "?mode=ro", uri=True)
    require(
        json.loads(old.execute("select spec from run where id=1").fetchone()[0]) == original(spec)
    )
    rows = list(old.execute("select * from done"))
    require({r[0] for r in rows} == set(order[:64]))
    spec["inherited"] = FIRST
    db = sqlite3.connect(HOME / "continued.sqlite")
    prepare(db, spec)
    with db:
        db.executemany("insert or ignore into done values(?,?,?,?)", rows)
    require(set(db.execute("select * from done")) >= set(rows))
    done = prepare(db, spec)
    require(set(done) <= jobs.keys())
    initial = len(done)

    def status(phase):
        now = time.time()
        rate = (len(done) - initial) / max(now - start, 1)
        atomic(
            HOME / "status.json",
            dict(
                phase=phase,
                updated=now,
                started=start,
                deadline=END,
                total=len(order),
                prior_excluded=spec["prior_excluded"],
                committed=len(done),
                recovered=initial,
                counts=Counter(done.values()),
                workers=WORKERS,
                eta_s=round((len(order) - len(done)) / rate) if rate else None,
                spec=stamp(spec),
                student_uses=[],
            ),
        )

    status("controls")
    isolated.controls()
    with ThreadPoolExecutor(WORKERS) as pool:
        for lo in range(0, len(order), CHUNK):
            batch = [u for u in order[lo : lo + CHUNK] if u not in done]
            if not batch:
                continue
            guard()
            phase = f"shard_{lo//CHUNK+1}"
            status(phase)
            pending = {pool.submit(run_one, jobs[u]): u for u in batch}
            for task in as_completed(pending):
                guard()
                r, outcome = task.result()
                uid = pending[task]
                require(uid == r["parent"])
                raw = json.dumps(r, sort_keys=True)
                with db:
                    db.execute("insert into done values(?,?,?,?)", (uid, raw, outcome, digest(raw)))
                done[uid] = outcome
                status(phase)
    guard()
    status("reconcile")
    require(prepare(db, spec) == done and len(done) == len(order))
    # References and action IDs only. No automatic addition to any training corpus.
    result = [
        (u, done[u], db.execute("select checksum from done where uid=?", (u,)).fetchone()[0])
        for u in order
    ]
    atomic(HOME / "decisions.json", result)
    atomic(
        HOME / "receipt.json", dict(spec=spec, counts=Counter(done.values()), rows=stamp(result))
    )
    status("finished")


if __name__ == "__main__":
    if sys.argv[1:] == ["status"]:
        print((HOME / "status.json").read_text())
    elif sys.argv[1:] == ["run"]:
        run()
    else:
        raise ValueError("queue command")
