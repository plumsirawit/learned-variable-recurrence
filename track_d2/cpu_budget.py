"""Cumulative zahedi ledger and review gate for new D2, E and F CPU work."""

from contextlib import contextmanager
import csv
import datetime as dt
import math
from decimal import Decimal
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time
from .guard import ROOT, CUTOFF, check

REPORTS = Path(__file__).resolve().parents[1] / "reports/track_d2"
LEDGER = REPORTS / "ledger.tsv"
REVIEWS = REPORTS / "cpu_reviews.json"
# Owner amendment 24 December 2026 ~18:35 CET (in-session, option (a)): base
# ceiling raised 220 -> 296 h so ~150 h remains (used 145.09 h at amendment).
# Milestone review gates preserved; final ceiling 296 h. More on request.
BASE_LIMIT = 296
LIMIT = 296
MILESTONES = (140, 180, 220, 260, 296)
PREP_END = dt.datetime.fromisoformat("2026-12-24T23:59:00+01:00").timestamp()
CORES = 128
EO_LIMIT = 32 * 3600
EO_CORES = CORES


def require(ok):
    if not ok:
        raise ValueError("CPU budget or review gate")


def total(lines):
    reader = csv.reader(lines, delimiter="\t")
    require(next(reader, None) == ["end_utc", "job", "wall_s", "cpu_s", "gpu_s", "result"])
    used = Decimal(0)
    for row in reader:
        require(len(row) == 6 and row[1])
        charge = Decimal(row[3])
        require(charge.is_finite() and charge >= 0)
        used += charge
    return used


def state(ledger=LEDGER, reviews=REVIEWS):
    raw = ledger.read_bytes().splitlines(keepends=True)
    require(len(raw) >= 638 and raw[-1].endswith(b"\n"))
    policy = json.loads(reviews.read_bytes())
    require(policy["limit_hours"] == LIMIT and tuple(policy["milestones"]) == MILESTONES)
    require(sha256(b"".join(raw[:638])).hexdigest() == policy["approval_prefix"])
    used = total(line.decode() for line in raw)
    done = policy["reviews"]
    require(len(done) <= len(MILESTONES))
    for mark, decision in zip(MILESTONES, done):
        n = decision["ledger_lines"]
        require(decision["hours"] == mark and 638 <= n <= len(raw))
        require(sha256(b"".join(raw[:n])).hexdigest() == decision["ledger_sha256"])
        at = total(line.decode() for line in raw[:n])
        require(at / 3600 >= mark - 1 and at <= mark * 3600)
        require(all(decision[k].strip() for k in ("cost", "coverage", "yield", "decision")))
    return used, MILESTONES[min(len(done), len(MILESTONES) - 1)]


def check_room(used, mark, seconds, cores, active=()):
    require(mark in MILESTONES and used >= 0)
    require(type(seconds) is int and seconds > 0 and type(cores) is int and 0 < cores <= CORES)
    require(all(0 < n <= CORES and s > 0 for n, s in active))
    require(sum(n for n, _ in active) + cores <= CORES)
    require(used + sum(n * s for n, s in active) + seconds * cores <= mark * 3600)


def eo_rows():
    lines = LEDGER.read_text().splitlines(keepends=True)
    return [lines[0], *(line for line in lines[1:] if line.split("\t")[1].startswith("eo_"))]


def eo_room(used, active, seconds, cores):
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "")
    require(time.time() + seconds < PREP_END)
    require(sum(n for n, _ in active) + cores <= EO_CORES)
    require(used + sum(n * s for n, s in active) + seconds * cores <= EO_LIMIT)


@contextmanager
def reserve(name, seconds, cores):
    """Reserve a job's hard outer bound. Use inside taskset and an external timeout.

    Log a conservative wall-time charge under lock. An interrupted holder without
    a closing receipt stays reserved until reconciliation, regardless of PID reuse.
    """
    check()
    require(re.fullmatch("[a-z][a-z0-9_-]{0,63}", name))
    require(len(os.sched_getaffinity(0)) <= cores and time.time() + seconds < CUTOFF - 300)
    root = ROOT / "cpu22"
    root.mkdir(mode=0o700, exist_ok=True)
    require(
        root.resolve() == root
        and root.stat().st_uid == os.getuid()
        and not root.stat().st_mode & 0o077
    )
    token = name + "-" + os.urandom(8).hex()
    with (root / "lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        active = []
        eo_active = []
        for job in root.glob("*.start"):
            if not job.with_suffix(".end").exists():
                old = json.loads(job.read_bytes())
                require(old["name"] != name)
                active.append((old["cores"], old["seconds"]))
                if old["name"].startswith("eo_"):
                    eo_active.append(active[-1])
        used, mark = state()
        check_room(used, mark, seconds, cores, active)
        if name.startswith("eo_"):
            eo_room(total(eo_rows()), eo_active, seconds, cores)
        if name.startswith("pc_"):
            require(time.time() + seconds < PREP_END)
        else:
            require(used + sum(n * s for n, s in active) + seconds * cores <= BASE_LIMIT * 3600)
        with (root / (token + ".start")).open("x") as f:
            json.dump(dict(name=name, seconds=seconds, cores=cores, start=time.time()), f)
            f.flush()
            os.fsync(f.fileno())
    start = time.monotonic()
    result = "failed"
    try:
        yield
        result = "completed"
    finally:
        elapsed = time.monotonic() - start
        charge = math.ceil(elapsed) * cores
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with (root / "lock").open("ab") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with LEDGER.open("a") as log:
                log.write(
                    f"{now}\t{name}\t{elapsed:.2f}\t{charge}\t0\t{result}, {cores}-core ceiling rounded up\n"
                )
                log.flush()
                os.fsync(log.fileno())
            if name.startswith("eo_"):
                mirror = REPORTS / "e_opt/ledger.tsv"
                tmp = mirror.with_suffix(".tmp")
                tmp.write_text("".join(eo_rows()))
                tmp.replace(mirror)
            with (root / (token + ".end")).open("x") as f:
                json.dump(dict(end=time.time(), elapsed=elapsed, cpu_s=charge), f)


if __name__ == "__main__":
    used, mark = state()
    print(
        json.dumps(
            dict(
                used_hours=float(used / 3600),
                limit=LIMIT,
                next_review=mark,
                remaining_hours=float(LIMIT - used / 3600),
            )
        )
    )
