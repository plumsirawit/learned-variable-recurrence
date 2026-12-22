"""Bounded consumer for the locally authored Track E private transport adapter."""

from csv import DictReader
import json
import os
from pathlib import Path
import sys
from time import time

from . import frozen
from .corpus import sha
from .guard import CUTOFF
from .shards import require

ADAPTER = "c8d8abf351fce7e86249740cfeeda658f44caa60009538062c1b01ffda3fde84"
REPORTS = Path(__file__).resolve().parents[1] / "reports/track_d2"


def run(action, pin):
    os.umask(0o077)
    end = time() + 120
    require(end < CUTOFF - 300)
    with (REPORTS / "ledger.tsv").open() as ledger:
        used = sum(float(row["cpu_s"]) for row in DictReader(ledger, delimiter="\t"))
    require(used + 4 * 125 < 100 * 3600 and len(os.sched_getaffinity(0)) <= 4)
    local = Path(os.environ["LVR_E_ENDPOINT"])

    def guard():
        frozen.guard()
        require(time() < end)
        for directory in (local, local.parent):
            frozen.private(directory)
            require(not any((directory / k).exists() for k in ("STOP", "REVOKED")))

    guard()
    adapter = Path(os.environ["PYTHONPATH"]) / "track_e" / "transport.py"
    require(adapter.resolve() == adapter and sha(adapter) == ADAPTER)
    from track_e import transport as t

    require(Path(t.__file__) == adapter and sha(adapter) == ADAPTER)
    t.private(local)
    if action == "confirm":
        result = t.confirm(local, pin)
    elif action == "probe":
        require(pin == t.verified_peer(local)[0]["reply"])
        result = t.probe_direct(local, guard)
    else:
        require(action in ("scratch", "scp"))
        result = t.delivery(local, pin, action, guard)
        t.stage(local, pin, guard)
    guard()
    return result


if __name__ == "__main__":
    try:
        receipt = run(*sys.argv[1:])
    except Exception as e:
        print("Private transport stopped", type(e).__name__, file=sys.stderr)
        sys.exit(1)
    print(json.dumps(receipt, sort_keys=True))
