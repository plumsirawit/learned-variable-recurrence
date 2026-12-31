"""Read-only aggregate counts for sizing the public Lean cache on another host."""

from collections import Counter
import json
import os
from pathlib import Path
from stat import S_ISDIR, S_ISREG, S_ISLNK

from .. import replay
from .full_tree import SOURCE
from .limits import check, require


def count_tree(root):
    counts = Counter()
    require(root.is_dir() and root.resolve() == root)
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=fail):
        check()
        for name in dirs + names:
            s = os.lstat(Path(directory) / name)
            if S_ISREG(s.st_mode):
                counts["files"] += 1
                counts["bytes"] += s.st_size
            elif S_ISDIR(s.st_mode):
                counts["directories"] += 1
            else:
                require(S_ISLNK(s.st_mode))
                counts["links"] += 1
    return counts


def fail(exc):
    raise exc


def measure():
    check()
    require(replay.runtime() == 9)
    roots = [Path(p) for p in replay.LIBS.split(":")]
    sysroot = replay.LEAN.parent.parent
    require(roots.pop() == sysroot / "lib/lean")
    totals = {k: Counter() for k in ("mathlib", "dependencies", "ir", "toolchain")}
    for lib in roots:
        require(lib.is_relative_to(SOURCE))
        if not lib.is_dir():
            require(lib == SOURCE / ".lake/packages/Cli/.lake/build/lib/lean")
            continue
        totals[
            "mathlib" if lib == SOURCE / ".lake/build/lib/lean" else "dependencies"
        ].update(count_tree(lib))
        ir = lib.parent.parent / "ir"
        if ir.is_dir():
            totals["ir"].update(count_tree(ir))
    totals["toolchain"].update(count_tree(sysroot))
    check()
    return totals


if __name__ == "__main__":
    from ..cpu_budget import reserve

    with reserve("pc_cachecount", 55, 1):
        check(55)
        print(json.dumps(measure(), sort_keys=True))
