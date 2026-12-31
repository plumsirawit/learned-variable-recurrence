"""Pre-state replay and discarded-branch controls. Synthetic only."""

import json
from pathlib import Path
import subprocess
import sys

from .span_census import REPORTS, a, check, f, immutable, require, reserve

SOURCE = Path(__file__).with_name("ActionReplay.lean")
PIN = "71ff2ca354d6a97523fa053f2a4f01b15aa7a3bf973d87af864978cccee6f344"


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
    close = ["exact True.intro", "match"]
    fail = ["exact 0", "error"]
    local = ["exact h", "match"]
    empty = ["fail", "unsupported"]
    require(
        rows
        == [
            [False, [close]],
            [False, [["skip", "open"], close]],
            [False, [fail, close]],
            [False, [fail, close]],
            [False, [["fail", "error"], close]],
            [False, [local]],
            [False, [["exact h", "different"], empty, close]],
            # Equal assignments cannot distinguish a discarded branch.
            [False, [local, empty, local]],
            [
                False,
                [["constructor", "open"], ["exact True.intro", "unsupported"], close],
            ],
            [True, [fail]],
        ]
    )
    check()
    return dict(
        source=PIN,
        implementation=f.sha(Path(__file__)),
        lean=f.sha(a.LEAN),
        cases=len(rows),
        failed_children_detected=3,
        discarded_different_assignment=1,
        indistinguishable_same_assignment=1,
        model_eligible=0,
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "programme_c" / ("action_replay" + label + ".json")
    require(not target.exists())
    with reserve("pc_actionreplay", 50, 2):
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
