"""Aggregate service observations. Never infer liveness from a persisted cursor."""

import datetime as dt
import json
import subprocess
import time
from .production import HOME, END, CHUNK


def service(name):
    p = subprocess.run(
        [
            "systemctl",
            "--user",
            "show",
            "lvr-d2-" + name + "-21.service",
            "-p",
            "ActiveState",
            "-p",
            "CPUUsageNSec",
            "-p",
            "MemoryCurrent",
            "-p",
            "ActiveEnterTimestampMonotonic",
        ],
        capture_output=True,
        text=True,
        timeout=5,
    )
    data = dict(line.split("=", 1) for line in p.stdout.splitlines() if "=" in line)
    if data.get("ActiveState") != "active":
        return dict(state=data.get("ActiveState", "unknown"))
    duration = time.monotonic() - int(data["ActiveEnterTimestampMonotonic"]) / 1e6
    cpu = int(data["CPUUsageNSec"]) / 1e9
    return dict(
        state="active",
        elapsed_s=round(duration),
        cpu_s=round(cpu, 2),
        average_cores=round(cpu / max(1, duration), 2),
        memory_mib=round(int(data["MemoryCurrent"]) / 2**20),
    )


def utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="seconds")


def snapshot():
    now = time.time()
    result = dict(utc=utc(now), cutoff=utc(END))
    for name, folder in (
        ("production", HOME),
        ("alternative", HOME / "audit"),
        ("suffix", HOME / "suffix"),
    ):
        unit = service(name)
        result[name] = unit
        unit["receipt_present"] = (folder / "receipt.json").is_file()
        path = folder / "status.json"
        if path.exists():
            x = json.loads(path.read_bytes())
            unit.update(
                {
                    k: x[k]
                    for k in [
                        "phase",
                        "total",
                        "committed",
                        "recovered",
                        "counts",
                        "checked",
                        "parts",
                        "attempts",
                        "wins",
                    ]
                    if k in x
                }
            )
            unit["cursor_age_s"] = round(now - x["updated"])
            if name == "suffix":
                unit["total"] = json.loads((folder / "spec.json").read_bytes())["limit"]
                unit["remaining"] = unit["total"] - x["checked"]
            if name == "production":
                unit["remaining"] = x["total"] - x["committed"]
                unit["shards"] = (x["total"] + CHUNK - 1) // CHUNK
                if unit["state"] == "active" and x["eta_s"] and unit["cursor_age_s"] < 180:
                    unit["uncapped_estimate"] = utc(x["updated"] + x["eta_s"])
    from . import native87, native87_status
    for lane, (_, token, _) in native87.PLANS.items():
        if (native87.PRIVATE / ("plan87-" + token + ".json")).is_file():
            unit = service("native87" + lane)
            unit.update(native87_status.observe(lane))
            result["native87" + lane] = unit
    from . import replay88
    for key in replay88.LANES:
        unit = service("replay88" + key)
        if native87.PRIVATE.is_dir() and (native87.PRIVATE / "runtime87.json").is_file():
            unit.update(replay88.observe(key))
        result["replay88" + key] = unit
    from . import h9_replay
    for key in h9_replay.LANES:
        unit = service("h9replay" + key)
        if (native87.PRIVATE / f"cursorH9-DifferentialGeometry-{key[1]}.json").is_file():
            unit.update(h9_replay.observe(key))
        result["h9replay" + key] = unit
    from . import h9_owner
    unit = service("h9ownerg")
    if (native87.PRIVATE / "cursorH9owner-DifferentialGeometry.json").is_file():
        unit.update(h9_owner.observe("g"))
    result["h9ownerg"] = unit
    from .cpu_budget import REPORTS
    for job, receipt in (
        ("fastvalidation", "fast_validation"),
        ("fastgapb", "fast_gap"),
        ("fastjointdev", "fast_joint_dev"),
        ("fastviews1", "h9_views1"),
        ("fastshadow1", "h9_shadow1"),
        ("fastconfirm", "h9_confirm"),
        ("fastvaljoint", "fast_validate"),
        ("fastend1", "fast_final"),
        ("fastex1", "h9_extension"),
        ("h9build1", "h9_build1"),
        ("fastreq1", "h9_requests"),
    ):
        unit = service("eopt-" + job)
        path = REPORTS / "e_opt" / (receipt + ".json")
        unit["receipt_present"] = path.is_file()
        if job.startswith("h9build") and unit["state"] == "active":
            cursor = native87.PRIVATE / ("h9-build-cursor-" + job[7:] + ".json")
            if cursor.is_file():
                record = json.loads(cursor.read_bytes())
                key = record["key"]
                if len(key) == 64 and set(key) <= set("0123456789abcdef"):
                    folder = native87.PRIVATE / ("h9-build-" + key)
                    unit["planned"] = record["planned"]
                    unit["module_receipts"] = sum(len(f.stem)==64 for f in folder.glob("*.json"))
        if unit["receipt_present"]:
            doc = json.loads(path.read_bytes())
            unit["admitted"] = doc["admitted"]
            if job.startswith("h9build") or receipt == "h9_extension":
                unit.update({k: doc[k] for k in ("planned", "matched", "finished", "failures", "covered", "missing") if k in doc})
            if receipt == "h9_requests":
                unit.update({k: doc[k] for k in ("modules", "submitted", "requested")})
            if "owners" in doc:
                unit["compiled_matches"] = doc["owners"]["matches"]
            if "ready_for_dedup" in doc.get("counts", {}):
                unit["ready_for_dedup"] = doc["counts"]["ready_for_dedup"]
            if "shadow" in doc and "delta" in doc:
                unit["trial_dense_positions"] = doc["delta"]["source"]["content"]
            if "builds" in doc:
                unit["modules"] = sum(v["modules"] for v in doc["builds"].values())
            if "rounds" in doc or "trials" in doc:
                rounds = doc.get("rounds", doc.get("trials"))
                unit["matches_by_round"] = [
                    [([a["matches"] for a in arm] if isinstance(arm, list) else arm["matches"])
                     for arm in pair] for pair in rounds
                ]
            if "equivalent" in doc:
                unit["equivalent"] = doc["equivalent"]
        result[job] = unit
    for order in ("a", "b"):
        name = "h9prefix" + order
        unit = service("eopt-" + name)
        cursor = native87.PRIVATE / ("h9-prefix-cursor-" + order + ".json")
        if cursor.is_file():
            record = json.loads(cursor.read_bytes())
            key = record["key"]
            if len(key) == 64 and set(key) <= set("0123456789abcdef"):
                folder = native87.PRIVATE / ("h9-prefix-" + key)
                unit["planned"] = record["tasks"]
                unit["module_receipts"] = sum(len(f.stem) == 64 for f in folder.glob("*.json"))
                unit["finished"] = (folder / "finished.json").is_file()
        reports = list((REPORTS / "e_opt").glob("h9_prefix_" + order + "[0-9]*.json"))
        if reports:
            last = max(reports, key=lambda p: int(p.stem.split("_")[-1][1:]))
            doc = json.loads(last.read_bytes())
            unit["last_slice"] = {k: doc[k] for k in (
                "attempt", "completed", "matched", "submitted", "files", "finished", "admitted"
            )}
        result[name] = unit
    from .programme_c.limits import WORK
    for name, stem in (("spancensus", "span_census"), ("commandspans", "command_spans"), ("parentspans", "parent_spans"), ("branchspans", "branch_spans"), ("closersample", "closer_sample"), ("chainsample", "chain_sample"), ("containersample", "container_sample"), ("innersample", "inner_sample"), ("chainbatch", "chain_batch")):
        unit = service("pc-" + name)
        unit["planned"] = 49 if name == "chainbatch" else (50 if name.endswith("sample") else 8743)
        logs = [p for p in WORK.glob(name+"*.log") if p.stem.removeprefix(name).isdigit()]
        if logs:
            latest = max(logs, key=lambda p: int(p.stem.removeprefix(name)))
            for line in latest.read_bytes().splitlines():
                if line.startswith(b"verified ") and line[9:].isdigit():
                    unit["processed"] = int(line[9:])
        reports = list((REPORTS / "programme_c").glob(stem+"[0-9]*.json"))
        if reports:
            last = max(reports, key=lambda p: int(p.stem.removeprefix(stem)))
            doc = json.loads(last.read_bytes())
            unit["last_slice"] = {k: doc[k] for k in ("complete", "finished", "grants")}
        result[name] = unit
    for stage, stem, progress in [("modulerange","module_range",b"verified"), ("rangereadback","range_readback",b"checked")]:
        jobs = {}
        for log in WORK.glob(stage + "*_*.log"):
            parts = log.stem.removeprefix(stage).split("_")
            if len(parts) == 2 and all(p.isdigit() for p in parts):
                lane, attempt = map(int, parts)
                jobs[lane] = max(attempt, jobs.get(lane, 0))
        for lane, attempt in jobs.items():
            name = stage + str(lane)
            unit = service("pc-" + name)
            log = WORK / f"{name}_{attempt}.log"
            for line in log.read_bytes().splitlines():
                fields = line.split()
                if len(fields) == 2 and fields[0] == progress and fields[1].isdigit():
                    unit["processed"] = int(fields[1])
            report = REPORTS / "programme_c" / f"{stem}{lane}_{attempt}.json"
            if report.exists():
                doc = json.loads(report.read_bytes())
                unit["last_slice"] = {k: doc[k] for k in ("complete", "finished", "grants", "unique", "lexical_pairs") if k in doc}
            result[name] = unit
    unit = service("pc-modulereadback")
    log = WORK / "modulereadback1.log"
    if log.is_file():
        for line in log.read_bytes().splitlines():
            if line.startswith(b"checked ") and line[8:].isdigit():
                unit["lanes_checked"] = int(line[8:])
    report = REPORTS / "programme_c/module_readback1.json"
    if report.is_file():
        doc = json.loads(report.read_bytes())
        unit.update(complete=doc["complete"], unique_pairs=doc["unique_pairs"], grants=doc["grants"])
    result["modulereadback"] = unit
    for lane in range(4):
        name = f"moduledraw{lane}"
        unit = service("pc-" + name)
        unit["planned"] = 50
        attempts = [int(p.stem.split("_")[-1]) for p in WORK.glob(name+"_[0-9]*.log")
                    if p.stem.split("_")[-1].isdigit()]
        if attempts:
            attempt = max(attempts)
            latest = WORK / f"{name}_{attempt}.log"
            for line in latest.read_bytes().splitlines():
                if line.startswith(b"verified ") and line[9:].isdigit():
                    unit["processed"] = int(line[9:])
            report = REPORTS / "programme_c" / f"module_draw{lane}_{attempt}.json"
            if report.exists():
                doc = json.loads(report.read_bytes())
                unit["last_slice"] = {k: doc[k] for k in ("complete", "finished", "grants", "unique")}
        result[name] = unit
    for worker, prefix in (("overlapreplay", "fm_overlap_replay"), ("mrreplay", "fm_research_replay")):
        unit = service("eopt-"+worker)
        logs = [p for p in native87.PRIVATE.glob(worker+"*.log")
                if p.stem.removeprefix(worker).isdigit()]
        if logs:
            latest = max(logs, key=lambda p: int(p.stem.removeprefix(worker)))
            for row in latest.read_bytes().splitlines():
                parts = row.split()
                if len(parts) == 4 and parts[0] == b"reloaded" and all(p.isdigit() for p in parts[1:]):
                    unit["proofs"], unit["selected"], unit["sample_size"] = map(int, parts[1:])
                if len(parts) == 2 and parts[0] in (b"libraries", b"bound") and parts[1].isdigit():
                    unit[parts[0].decode()] = int(parts[1])
                if len(parts) == 2 and parts[0] == b"verified" and parts[1].isdigit():
                    unit["completed"] = int(parts[1])
        reports = list((REPORTS / "e_opt").glob(prefix+"[0-9]*.json"))
        if reports:
            last = max(reports, key=lambda p: int(p.stem.removeprefix(prefix)))
            doc = json.loads(last.read_bytes())
            unit["last_slice"] = {k: doc[k] for k in (
                "selected", "completed", "sample_size", "passed", "unmatched", "pending", "finished", "admitted"
            )}
        result[worker] = unit
    result["gpualert"] = service("gpualert")
    for name, stage, attempt in (("views", "views", "1"), ("copy", "views", "3"),
                                 ("pack", "pack", "1"), ("repack", "pack", "3")):
        unit = service("eopt-h9next" + name)
        log = native87.PRIVATE / f"h9next{stage}{attempt}.log"
        if log.exists():
            for line in log.read_bytes().splitlines():
                fields = line.split()
                if len(fields) == 2 and fields[1].isdigit():
                    if fields[0] in (b"paired", b"rights"):
                        unit[fields[0].decode()+"_modules"] = int(fields[1])
                    elif fields[0] == b"joined":
                        unit["scopes"] = int(fields[1])+1
        report = REPORTS / "e_opt" / f"h9_next_{stage}{attempt}.json"
        if report.is_file():
            doc = json.loads(report.read_bytes())
            unit.update(counts=doc.get("delta", doc["counts"]), admitted=doc["admitted"])
        result["h9next"+name] = unit
    unit = service("eopt-h9compiled")
    cursor = native87.PRIVATE / "h9-compiled-cursor.json"
    if cursor.is_file():
        record = json.loads(cursor.read_bytes())
        key = record["key"]
        if len(key) == 64 and set(key) <= set("0123456789abcdef"):
            folder = native87.PRIVATE / ("h9-compiled-" + key)
            unit["planned"] = record["tasks"]
            unit["module_receipts"] = sum(len(f.stem) == 64 for f in folder.glob("*.json"))
            unit["finished"] = (folder / "finished.json").is_file()
    reports = list((REPORTS / "e_opt").glob("h9_compiled[0-9]*.json"))
    if reports:
        last = max(reports, key=lambda p: int(p.stem.removeprefix("h9_compiled")))
        doc = json.loads(last.read_bytes())
        unit["last_slice"] = {k: doc[k] for k in (
            "attempt", "completed", "matched", "submitted", "files", "finished", "admitted"
        )}
    result["h9compiled"] = unit
    from . import owner91
    for key in ("g", "n"):
        first = service("owner91" + key)
        second = service("owner91x" + key)
        unit = first if first["state"] == "active" else second
        unit["initial_state"] = first["state"]
        if native87.PRIVATE.is_dir() and (native87.PRIVATE / "runtime87.json").is_file():
            unit.update(owner91.observe(key))
        result["owner91" + key] = unit
    return result


if __name__ == "__main__":
    print(json.dumps(snapshot(), sort_keys=True, indent=2))
