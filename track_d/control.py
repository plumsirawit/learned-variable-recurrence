import os
import signal
import time
from datetime import datetime
from pathlib import Path

ROOT = Path('/tmp/lvr-spongn/track-d')
SHARED = ROOT.parent
COORD = SHARED / 'coordination'
END = datetime.fromisoformat('2026-12-22T02:44:00+00:00').timestamp()
interrupted = False


def interrupt(*_):
    global interrupted
    interrupted = True


def blocked():
    return (interrupted or time.time() >= END - 300 or
            any((d / flag).exists() for flag in ('STOP', 'PAUSE')
                for d in (ROOT, ROOT/'repo', SHARED, COORD, Path('/tmp/spongn/learned-variable-recurrence'))))


def start():
    if blocked():
        raise SystemExit('Track D stopped, paused or expired')
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupt)


def atomic(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(data)
    os.replace(tmp, path)
