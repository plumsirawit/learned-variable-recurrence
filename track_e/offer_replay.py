"""Offline replay of the full pinned original offers for non-Mathlib sources."""

from pathlib import Path
import sys
import os

from .original import check_jobs, originals, profile
from .digest_offer import check


def replay(base, private, label, dest):
    check(
        label in ("longstd", "range", "stdmap", "longmore", "volume", "replaycore", "replaypartial")
    )
    jobs = list(originals(base, private, label))
    check_jobs(
        base, private, dest, jobs, {k: v for k, v in profile(label).items() if k != "replay"}
    )


if __name__ == "__main__":
    os.umask(0o077)
    replay(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
