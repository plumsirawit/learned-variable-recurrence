#!/usr/bin/env python3
"""Resource guard: re-evaluates the resource profile every 60 s.

Run inside tmux session `lvr` (window `guard`):
    nice -n 19 python3 scripts/guard.py
Writes /tmp/lvr-spongn/profile.json (read by training chunks at chunk start and
polled during chunks) and logs profile transitions to /tmp/lvr-spongn/guard.log.
`--once` prints one evaluation and exits.
"""
import json
import signal
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.resources import guard_tick, sentinel  # noqa: E402

INTERVAL_S = 60


def main() -> None:
    if "--once" in sys.argv:
        print(json.dumps(asdict(guard_tick()), indent=1))
        return
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    while not sentinel("STOP"):
        try:
            guard_tick()
        except Exception as e:  # noqa: BLE001  keep guarding; chunks fail safe on stale profile
            print(f"guard error: {e!r}", file=sys.stderr, flush=True)
        time.sleep(INTERVAL_S)


if __name__ == "__main__":
    main()
