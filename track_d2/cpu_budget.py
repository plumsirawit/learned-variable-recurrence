"""Cumulative Zahedi CPU cap and non-blocking reports for new D2, E and F CPU work."""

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
# 27 Dec 2026, director 0203ad6: only the cumulative cap limits CPU hours.
# 28 Dec 2026, director 1da57b6 (Programme C evaluation, on Plum's authorization):
# cap raised 320 -> 400 CPU-hours, used only to finish the 72-cell evaluation
# sooner. Older milestones remain in the accounting history as reporting reminders.
# 29 Dec 2026, director bbb9534 (follow-up A CPU guard): once wave 2 is complete,
# cap raised 400 -> 550 CPU-hours for follow-up A only (400 evaluation + <=150 A),
# frozen order Valid s41, Valid s42, Test s41, Test s42; stop A at 550 h total.
# 30 Dec 2026, all-cards standing order Addendum 2. Count A within the shared cap.
LIMIT = 800
FOLLOWUP_A_HOURS = 500
FOLLOWUP_A_PREFIX = "eval_fa_"
BASE_LIMIT = LIMIT
MILESTONES = (140, 180, 220, 260, 296, 320, LIMIT)
PREP_END = dt.datetime.fromisoformat("2026-12-24T23:59:00+01:00").timestamp()
CORES = 128
EO_LIMIT = 32 * 3600
EO_CORES = CORES


def require(ok):
    if not ok:
        raise ValueError("CPU budget or accounting integrity")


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


def accounting(ledger=LEDGER, reviews=REVIEWS):
    raw = ledger.read_bytes().splitlines(keepends=True)
    require(len(raw) >= 638 and raw[-1].endswith(b"\n"))
    policy = json.loads(reviews.read_bytes())
    require(policy["limit_hours"] == LIMIT and tuple(policy["milestones"]) == MILESTONES)
    require(policy["followup_a_limit_hours"] == FOLLOWUP_A_HOURS)
    require(sha256(b"".join(raw[:638])).hexdigest() == policy["approval_prefix"])
    used = total(line.decode() for line in raw)
    done = policy["reviews"]
    require(len(done) <= len(MILESTONES))
    for mark, decision in zip(MILESTONES, done):
        n = decision["ledger_lines"]
        require(decision["hours"] == mark and 638 <= n <= len(raw))
        require(sha256(b"".join(raw[:n])).hexdigest() == decision["ledger_sha256"])
        at = total(line.decode() for line in raw[:n])
        # The historical 140 h review was filed just before crossing.
        # Later reports may be filed after a job crosses a milestone.
        require(at >= (mark - 1 if mark == 140 else mark) * 3600)
        require(all(decision[k].strip() for k in ("cost", "coverage", "yield", "decision")))
    return used, MILESTONES[len(done):]


def state(ledger=LEDGER, reviews=REVIEWS):
    """Return charged seconds and the hard reservation ceiling in hours."""
    used, _ = accounting(ledger, reviews)
    return used, LIMIT


def check_room(used, mark, seconds, cores, active=()):
    require(mark in MILESTONES and used >= 0)
    require(type(seconds) is int and seconds > 0 and type(cores) is int and 0 < cores <= CORES)
    require(all(0 < n <= CORES and s > 0 for n, s in active))
    require(sum(n for n, _ in active) + cores <= CORES)
    require(used + sum(n * s for n, s in active) + seconds * cores <= LIMIT * 3600)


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
        followup_reserved = 0
        for job in root.glob("*.start"):
            if not job.with_suffix(".end").exists():
                old = json.loads(job.read_bytes())
                require(old["name"] != name)
                active.append((old["cores"], old["seconds"]))
                if old["name"].startswith(FOLLOWUP_A_PREFIX):
                    followup_reserved += old["cores"] * old["seconds"]
                if old["name"].startswith("eo_"):
                    eo_active.append(active[-1])
        used, mark = state()
        check_room(used, mark, seconds, cores, active)
        if name.startswith(FOLLOWUP_A_PREFIX):
            with LEDGER.open() as ledger:
                charged = sum(
                    Decimal(row["cpu_s"]) for row in csv.DictReader(ledger, delimiter="\t")
                    if row["job"].startswith(FOLLOWUP_A_PREFIX)
                )
            require(charged + followup_reserved + seconds * cores <= FOLLOWUP_A_HOURS * 3600)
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
    used, pending = accounting()
    print(
        json.dumps(
            dict(
                used_hours=float(used / 3600),
                limit=LIMIT,
                next_review=pending[0] if pending else None,
                reports_due=[m for m in pending if used >= m * 3600],
                reviews_block_launch=False,
                remaining_hours=float(LIMIT - used / 3600),
            )
        )
    )
