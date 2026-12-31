"""Shared preparation controls, in addition to per-service hard time and CPU bounds."""
import os
import shutil
import time

from ..cpu_budget import PREP_END, require
from ..frozen import guard
from ..guard import ROOT
from ..custody_run import private

WORK = ROOT / "programme_c"
CAP = 150 * 2**30


def check(seconds=0):
    guard()
    require(0 <= seconds and time.time() + seconds < PREP_END)
    require(not any((WORK / k).exists() for k in ("STOP", "REVOKED")))
    require(not any((ROOT.parent / "lvr-e-private" / k).exists() for k in ("STOP", "REVOKED")))


def room(extra):
    check()
    os.umask(0o077)
    WORK.mkdir(mode=0o700, exist_ok=True)
    private(WORK)
    used = 0
    for path in WORK.rglob("*"):
        require(not path.is_symlink())
        used += path.stat().st_size
    require(0 <= extra <= CAP - used and shutil.disk_usage(WORK).free > extra + CAP)
