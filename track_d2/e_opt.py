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
    start = group()
    before = counters()
    yield
    delta = [round(b-a, 6) for a, b in zip(before, counters())]
    STAGES[name] = dict(zip(("wall_s", "cpu_s", "read_B", "write_B", "disk_write_B"), delta))
    if start:
        end = group()
        STAGES[name].update(group_cpu_s=(end[0] - start[0]) / 1e6, group_highwater_B=end[1])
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


def packing(mode, cores):
    from . import scale_store as s, shards
    import tempfile
    import sqlite3
    from unittest.mock import patch
    from collections import Counter

    pin = "d30645f2163191db75fb98915383fb0b7a0fbe8c0e4d2bfde0fa5fa4e56590ff"
    require(int(os.environ["RAYON_NUM_THREADS"]) == cores)
    with measure("frozen_inputs"):
        m, offers = s.verified()
        files = [s.BASE / "direct.jsonl", *(s.paths(k)[0] / "direct.jsonl" for k in offers)]
        hashes = [m["records"], *(r["files"]["direct.jsonl"] for r in offers.values())]
        parents = [s.screened_verify.CURRENT, *(r["pin"] for r in s.OFFERS.values())]
        for label in (s.STAGED, s.FRESH):
            f = s.private(s.ROOT / label / pin)
            require(sha(f) == pin)
        reference = json.loads(f.read_bytes())
        config = reference["config"]
        require(parents == reference["parents"] and config["tokenizer"] == m["tokenizer"])
        require(config["controls"] == m["controls"] and config["separate_views"])
        require(not config["training"] and not config["release"])
        require(config["builder"] == sha(Path(s.__file__)) and config["loader"] == sha(Path(shards.__file__)))
        tok = s.Tokenizer.from_file(str(s.BASE / "tokenizer.json"))
    root = Path(tempfile.mkdtemp(prefix="eopt-", dir=s.ROOT))
    cost = Counter()
    connect = sqlite3.connect
    batch = s.packed_batch

    def elapsed(tag, t, c):
        cost[tag + "_wall_s"] += time.perf_counter() - t
        cost[tag + "_cpu_s"] += time.process_time() - c

    class Meter(sqlite3.Connection):
        def execute(self, sql, *args):
            if not sql.startswith("insert or ignore into seen"):
                return super().execute(sql, *args)
            t, c = time.perf_counter(), time.process_time()
            value = super().execute(sql, *args)
            elapsed("dedup", t, c)
            cost["attempts"] += 1
            cost["duplicates"] += int(not value.rowcount)
            return value

    def timed_batch(*args):
        t, c = time.perf_counter(), time.process_time()
        items = list(batch(*args))
        elapsed("bpe", t, c)
        return iter(items)

    def blocks(i, pos):
        yield from s.stream(files[i], i, tok, m["controls"], pos)
        require(sha(files[i]) == hashes[i])

    def run(name, prefix):
        cost.clear()
        with measure(name):
            digest, doc = shards.append(root, config, prefix, blocks, s.guard)
        STAGES[name]["nested"] = dict(cost)
        STAGES[name]["store_B"] = sum(f.stat().st_size for f in root.iterdir())
        return digest, doc

    with patch.object(sqlite3, "connect", lambda *a, **kw: connect(*a, **kw, factory=Meter)), \
            patch.object(s, "packed_batch", timed_batch):
        if mode == "append":
            run("prefix", parents[:s.REGISTRY["previous_parents"]])
        digest, doc = run(mode, parents)
        require(digest == pin and doc == reference)
        digest2, doc2 = run("unchanged", parents)
        require(digest2 == digest and doc2 == doc and not cost)
    with measure("readback"):
        totals = s.verify_read(root, digest, doc)
        s.guard()
    return dict(snapshot=digest, parents=len(parents), chunks=len(doc["chunks"]),
                roles=totals, exact=True)


def grants():
    from .owner91 import ENGINE
    require(sha(E / "track_e/cache_grants.py") == ENGINE["cache_grants.py"])
    from track_e import paired90, cache_grants
    selected = 0
    with measure("role_preflight"):
        for scope in paired90.SCOPES:
            original = E / "reports/track_e" / f"paired90_{scope[0]}.json"
            doc = cache_grants.verify(PRIVATE, guard, scope)
            require(doc == json.loads(original.read_bytes()) and not doc["uses"])
            selected += doc["selected"]
    require(selected == 213)
    return dict(exact=True, selected=selected, manifests=6)


def aggregate():
    from collections import Counter
    from .custody_run import Z, private
    counts = Counter()
    with measure("public_receipts"):
        for i in range(33, 37):
            path = E / "reports/track_e" / f"screening{i}.json"
            for d in json.loads(path.read_bytes()).values():
                n = d["offer"]["roles"]["proof_supervision"]
                require(n == sum(d["outcomes"].values()))
                counts.update(d["outcomes"])
                counts.update(offered=n, retained=d["retained"])
    require(counts["offered"] == 10789 and counts["retained"] == 1049)
    # Observe only timestamps, end-record checksums and file sizes.
    # Never load a comparison payload, protected index or candidate disposition.
    totals = {}
    events = json.loads((REPORTS / "exposure2.json").read_bytes())["events"]
    with measure("historical_accounting"):
        for row in events:
            if not "2026-12-22T15:39:19" <= row["start_utc"] < "2026-12-22T17:39:04":
                continue
            guard()
            task = row["task"]
            require(task in {"intake", "compare", "selection"})
            label = row["job"]
            require(Path(label).name == label and label not in {".", ".."})
            audit = private(Z / "audit" / (label + ".end"))
            require(sha(audit) == row["audit"])
            event = json.loads(audit.read_bytes())
            require(event["exit"] == row["exit"] and not event["manual_pairs"] and not event["scoring"]
                    and not event["student"] and event["task"] == task)
            if event["exit"]:
                require(task == "intake" and event["exit"] == 1)
                task = "failed_intake"
            folder = private(Z / "work" / label)
            size = sum(p.stat().st_size for p in folder.iterdir() if p.is_file() and not p.is_symlink())
            stage = totals.setdefault(task, Counter())
            stage.update(jobs=1, output_B=size, worker_s=event["ended"] - event["started"])
    require([totals[k]["jobs"] for k in ("intake", "compare", "selection", "failed_intake")] == [8, 8, 8, 1])
    return dict(counts=counts, historical=totals)


def fixture():
    """Exercise the same exact-set kernel with invented data only."""
    import random
    import subprocess
    import tempfile
    from .custody.compare import Index
    from .guard import ROOT

    root = Path(tempfile.mkdtemp(prefix="eopt-fixture-", dir=ROOT))
    so = root / "index.so"
    with measure("compile"):
        subprocess.run(["g++", "-std=c++17", "-O2", "-fPIC", "-shared",
                        str(Path(__file__).with_name("custody") / "overlap.cpp"),
                        "-o", str(so)], check=True)
    rng = random.Random(329)
    rows = [sorted(rng.sample(range(10000), 60)) for _ in range(2048)]
    inputs = rows + [sorted(rng.sample(range(12500), 60)) for _ in range(16000)]
    for threshold in (70, 75):
        with measure(f"index{threshold}"):
            index = Index(rows, threshold, so)
            index.sample(list(range(300)))
            for i, values in enumerate(inputs):
                if i % 1000 == 0:
                    guard()
                hits = index.query(values)
                require(hits == ({i: 3} if i < len(rows) else {}))
    return dict(rows=len(rows), queries_per_channel=len(inputs), synthetic=True,
                library_B=so.stat().st_size)


def group():
    path = Path("/proc/self/cgroup").read_text().strip().split("::")[-1]
    if not Path(path).name.startswith("lvr-d2-eopt-"):
        return None
    root = Path("/sys/fs/cgroup") / path.lstrip("/")
    cpu = dict(line.split() for line in (root / "cpu.stat").read_text().splitlines())
    return int(cpu["usage_usec"]), int((root / "memory.peak").read_text())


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
        elif mode in {"append", "fresh", "parallel"}:
            result = packing(mode, cores)
        elif mode in {"ownerg", "ownern", "meter_n"}:
            from . import e_opt_owner
            result = e_opt_owner.run(mode[-1], measure, STAGES)
            result["harness"] = sha(Path(e_opt_owner.__file__))
        elif mode in {"grants", "aggregate", "fixture"}:
            result = {"grants": grants, "aggregate": aggregate, "fixture": fixture}[mode]()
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
