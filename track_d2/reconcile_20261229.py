"""One-off settlement of the four interrupted 29 December services.

The director confirmed absence by 19:14 CET. Only the original four start
seconds, job names, affinities and bounds qualify. Preview by default.
"""

import argparse
import datetime as dt
import fcntl
import json
import math
import os

from . import cpu_budget as budget
from .cpu_budget import require

UTC = dt.timezone.utc
END = dt.datetime(2026, 12, 29, 18, 14, tzinfo=UTC)
# UTC start second, cores, reserved seconds. Never infer death from age.
JOBS = {
    "eval_fa_fa1a": ("17:47:06", 1, 61200),
    "eval_fa_fa1b": ("17:47:08", 1, 100800),
    "eval_fa_fa1c": ("17:47:11", 1, 79200),
    "stp_pilot": ("18:06:39", 4, 6300),
}


def plan(root, ledger):
    rows = ledger.read_text().splitlines()
    pending = []
    for name, (clock, cores, bound) in JOBS.items():
        expected = f"2026-12-29T{clock}"
        matches = []
        for path in root.glob(name + "-*.start"):
            require(path.is_file() and not path.is_symlink())
            entry = json.loads(path.read_bytes())
            start = dt.datetime.fromtimestamp(entry["start"], UTC)
            if start.isoformat(timespec="seconds")[:19] == expected:
                matches.append((path, entry, start))
        require(len(matches) == 1)
        path, entry, start = matches[0]
        require((entry["name"], entry["cores"], entry["seconds"]) == (name, cores, bound))
        elapsed = END.timestamp() - entry["start"]
        require(0 < elapsed < bound)
        charge = math.ceil(elapsed) * cores
        result = "reconciled_interrupted"
        row = (
            f"{END.isoformat()}\t{name}\t{elapsed:.6f}\t{charge}\t0\t"
            f"{result}, start_utc={start.isoformat()}, {cores}-core ceiling rounded up"
        )
        receipt = dict(start=entry["start"], end=END.timestamp(), elapsed=elapsed,
                       cpu_s=charge, result=result)
        marker = path.with_suffix(".end")
        require(not marker.is_symlink())
        existing = [line for line in rows if line.split("\t")[1] == name
                    and dt.datetime.fromisoformat(line.split("\t")[0]) >= start]
        if marker.exists():
            require(json.loads(marker.read_bytes()) == receipt and existing.count(row) == 1)
            continue
        # Recover a crash between a durable ledger append and receipt creation.
        require(existing in ([], [row]))
        pending.append((marker, receipt, None if existing else row))
    return pending


def reconcile(apply=False):
    budget.check()
    require(dt.datetime.now(UTC) >= END)
    root = budget.ROOT / "cpu22"
    require(root.resolve() == root and root.stat().st_uid == os.getuid())
    require(not root.stat().st_mode & 0o077)
    with (root / "lock").open("r+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        before, limit = budget.state()
        pending = plan(root, budget.LEDGER)
        added = sum(r["cpu_s"] for _, r, row in pending if row)
        require(before + added <= limit * 3600)
        if apply and pending:
            with budget.LEDGER.open("a") as log:
                for marker, receipt, row in pending:
                    if row:
                        log.write(row + "\n")
                        log.flush()
                        os.fsync(log.fileno())
                    with marker.open("x") as out:
                        json.dump(receipt, out)
                        out.flush()
                        os.fsync(out.fileno())
            require(budget.state()[0] == before + added)
            require(not plan(root, budget.LEDGER))
        return len(pending), added


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        count, seconds = reconcile(args.apply)
    except (OSError, RuntimeError, ValueError, KeyError, IndexError, TypeError):
        raise SystemExit("Reconciliation stopped. Verify original receipts and ledger.") from None
    print("applied" if args.apply else "preview", count, "reservations,", seconds, "CPU-seconds")
