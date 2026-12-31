"""Regression for original tactic nodes surviving branch failure. Synthetic only."""

import json
from pathlib import Path
import subprocess
import sys

from .span_census import REPORTS, a, check, f, immutable, require, reserve

SOURCE = Path(__file__).with_name("ActionFixture.lean")
PIN = "a49cebb2799670b540ee8efac9f1ff33db999090dc592591991caeb89772ad54"


def run():
    check(50)
    require(f.sha(SOURCE) == PIN)
    proc = subprocess.run(
        [str(a.LEAN), "-j1", "--run", str(SOURCE)],
        capture_output=True,
        check=True,
        timeout=40,
    )
    require(not proc.stderr)
    rows = list(map(json.loads, proc.stdout.splitlines()))
    close = ["exact True.intro", [1, 0]]
    fail = ["exact 0", [1, 1]]
    require(
        rows
        == [
            [False, [close]],
            [False, [["skip", [1, 1]], close]],
            [False, [fail, close]],
            [False, [fail, close]],
            [False, [["fail", [1, 1]], close]],
            [False, [["exact h", [1, 0]]]],
            [True, [["exact 0", [1, 0]]]],
        ]
    )
    check()
    return dict(
        source=PIN,
        implementation=f.sha(Path(__file__)),
        lean=f.sha(a.LEAN),
        cases=len(rows),
        clean_with_failed_inner=3,
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "programme_c" / ("action_fixture" + label + ".json")
    require(not target.exists())
    with reserve("pc_actionfixture", 50, 2):
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
