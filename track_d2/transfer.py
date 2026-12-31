"""Bounded consumer for the locally authored Track E private transport adapter."""

from .cpu_budget import reserve
import json
import os
from pathlib import Path
import sys
from time import time

from . import frozen
from .corpus import sha
from .guard import CUTOFF
from .shards import require

ADAPTER = "7a2366f08f30a6b1140c50983526d6432011eda404e529cdd3dcc65f9a502810"


def run(action, pin):
    with reserve("transport", 125, 4):
        return _run(action, pin)


def _run(action, pin):
    os.umask(0o077)
    end = time() + 120
    require(end < CUTOFF - 300)
    local = Path(os.environ["LVR_E_ENDPOINT"])

    archive = Path(os.environ["LVR_E_ARCHIVE"]) if action == "renewed" else local
    require(archive.parent == local.parent)

    def guard():
        frozen.guard()
        require(time() < end)
        for directory in (local, archive, local.parent):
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
    elif action == "renewed":
        result = t.delivery(local, pin, "scratch", guard, archive=archive)
        t.stage(archive, pin, guard)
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
