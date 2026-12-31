"""Isolate the single additional mismatch without revealing input data."""

from pathlib import Path
import json
import re
import sys

from . import batch_replay as b
from .span_census import (
    check,
    digest,
    immutable,
    private,
    require,
    reserve,
    WORK,
    REPORTS,
)

PIN = "cca836464b280dfbd81704960f102f0adfbf533c4acaa973f0ca8154e14caa33"


PRIOR = "1bea8d540ce5a8ce3adb83d2af1af962b8740201cb2b30283633f0a3b9526068"
SUFFIX = Path(__file__).with_name("Difference.lean.inc")


def diagnose(cmd, text, path, goal, lo, hi):
    check(20)
    proc = b.sp.run(
        cmd,
        input=b.s.encode([text, [path, [goal, [lo, hi]]]]) + bytes([10]),
        capture_output=True,
        timeout=18,
    )
    require(not proc.returncode and not proc.stderr)
    status = proc.stdout.decode().strip()
    require(
        status
        in b.single.RESULTS
        | {
            "recorded_open",
            "observed_sorry",
            "outer_incomplete",
            "local_pending_outer_match",
            "local_pending_outer_differs",
            "local_outer_differ",
            "metadata_only",
            "expression_differs",
        }
    )
    return status


def run():
    check(85)
    prior = b.read(b.OUT / "batch_difference1.json", PRIOR)
    require(
        prior["parent"] == PIN
        and prior["same_prefix"] == prior["own_prefix"] == "mismatch"
    )
    ref = b.read(b.OUT / "batch_replay1.json", PIN)
    require(b.s.f.sha(Path(b.__file__)) == ref["implementation"])
    root = private(WORK / ("batch-replay-" + ref["engine"]))
    keys = []
    cases = []
    for req in b.batches():
        k = digest([ref["engine"], req])
        h = private(root / k).read_text()
        require(re.fullmatch("[0-9a-f]{64}", h))
        rec = json.loads(private(root / h).read_bytes())
        require(digest(rec) == h and rec["input"] == k)
        keys.append(h)
        src, (path, queries) = req
        for (goal, (lo, hi)), status in zip(queries, rec["results"], strict=True):
            if status == "mismatch":
                cases.append((src, path, goal, lo, hi))
    require(digest(keys) == ref["commitment"] and len(cases) == 1)
    [(src, path, goal, lo, hi)] = cases
    short = src.encode()[:hi].decode() + "\n"
    require(len(short) < len(src) and b.s.f.sha(b.single.LEAN) == b.single.PIN)
    cmd = b.s.a.command()
    cmd[cmd.index("--cpu=400")] = "--cpu=18"
    j = cmd.index(str(b.s.a.SOURCE))
    head, rest = b.single.LEAN.read_bytes().split(b"      if !t.goalsAfter.isEmpty")
    _, tail = rest.split(b"  catch _ =>")
    code = head + SUFFIX.read_bytes() + b"  catch _ =>" + tail
    source = WORK / ("Difference-" + b.sha256(code).hexdigest() + ".lean")
    immutable(source, code)
    cmd[j] = str(source)
    solo = [diagnose(cmd, text, path, goal, lo, hi) for text in (src, short)]
    check()
    return dict(
        parent=PRIOR,
        lean=b.s.f.sha(source),
        implementation=b.s.f.sha(Path(__file__)),
        same_prefix=solo[0],
        own_prefix=solo[1],
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("difference_kind" + label + ".json")
    require(not dest.exists())
    with reserve("pc_differencekind", 85, 2):
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
