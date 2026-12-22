"""CPU-only E-Opt measurements. No raw data, matching keys or decisions exported."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import resource
import sys
import time

from .cpu_budget import REPORTS, reserve
from .native87 import guard, PRIVATE, sha
from .shards import require

OUT = REPORTS / "e_opt"
E = PRIVATE.parent / "lvr-track-e"
STAGES = {}


def counters():
    io = dict(line.split(": ") for line in Path("/proc/self/io").read_text().splitlines())
    return (time.perf_counter(), time.process_time(), int(io["rchar"]), int(io["wchar"]),
            int(io["write_bytes"]))


@contextmanager
def measure(name):
    guard()
    require(name not in STAGES)
    before = counters()
    yield
    delta = [round(b-a, 6) for a, b in zip(before, counters())]
    STAGES[name] = dict(zip(("wall_s", "cpu_s", "read_B", "write_B", "disk_write_B"), delta))
    STAGES[name]["process_peak_KiB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    guard()


def evidence(mode):
    from .owner91 import ENGINE, PINS
    code = E / "track_e"
    require(all(sha(code / f) == digest for f, digest in (PINS | ENGINE).items()))
    from track_e import closure92, rights88
    require(Path(closure92.__file__).resolve() == code / "closure92.py")
    with measure(mode):
        if mode == "rights":
            expected = "rights88"
            result = rights88.audit(PRIVATE, guard)
        else:
            expected = "closure92" + mode[-1]
            result = closure92.audit(PRIVATE, guard, mode[-1])
        receipt = E / "reports/track_e" / (expected + ".json")
        require(result == json.loads(receipt.read_bytes()) and not result["uses"])
        return dict(check=expected, matched=True, units=result.get("modules", 3520))


def tests():
    import unittest
    with measure("tests"):
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            ["track_d2.test_cpu_budget", "track_d2.test_shards", "track_d2.test_custody"])
        result = unittest.TextTestRunner().run(suite)
        require(result.wasSuccessful())
    return dict(passed=result.testsRun)


def main():
    os.umask(0o077)
    mode, n, limit = sys.argv[1:]
    cores, seconds = int(n), int(limit)
    guard()
    require(0 < seconds <= 120 and 1 <= cores <= 4)
    with reserve("eo_" + mode, seconds + 3, cores):
        if mode in {"rights", "closureg", "closuren"}:
            result = evidence(mode)
        elif mode == "tests":
            result = tests()
        else:
            raise ValueError("unknown mode")
        guard()
        doc = dict(mode=mode, cores=cores, stages=STAGES, result=result, added=0, gpu_s=0,
                   worker=sha(Path(__file__)))
        with (OUT / (mode + ".json")).open("x") as out:
            json.dump(doc, out, indent=2, sort_keys=True)
            out.write("\n")
        print(json.dumps(doc), flush=True)


if __name__ == "__main__":
    main()
