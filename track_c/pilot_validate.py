"""Reconcile complete logs from disk. Abort on missing, extra or inconsistent records."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from pilot_manifest import MANIFEST
from pilot_slate import cpu_slate, schedules, replay
from prefix import sha, training


def require(ok, what):
    if not ok:
        raise ValueError(what)


def key(row):
    return row["file"], row["decl_line"]


def validate(out):
    def read(name):
        return list(map(json.loads, (out / f"{name}.jsonl").read_text().splitlines()))

    planned = json.loads((out/"manifest.json").read_text())
    require(sha(json.dumps(planned, sort_keys=True)) == MANIFEST, "manifest integrity")
    keys = list(map(key, planned))
    require(len(set(keys)) == len(keys) == 128 and all(training(r) for r,_ in keys), "train selection")
    slates, results, calls, files, setup = map(read, ["slates", "results", "calls", "files", "setup"])
    require(list(map(key, slates)) == list(map(key, results)) == keys, "declaration coverage")
    require([r["file"] for r in files] == list(dict.fromkeys(k[0] for k in keys)), "file coverage")
    require(Counter(s["file"] for s in setup) == Counter({f["file"]:f["clocks"].get("transactions", 0)
                                                        for f in files}), "setup coverage")
    totals, kinds, arms, bins = Counter(), Counter(), defaultdict(Counter), Counter()
    for f in files:
        totals.update(f["clocks"])
    pos = 0
    for item, slate, result in zip(planned, slates, results):
        rel, line = key(item)
        require(all(s[k] == v for k,v in item.items() for s in [slate,result]), "identity")
        require(slate["candidates"] == cpu_slate(f"{rel}:{line}"), "candidate identity")
        feature = slate["feature"]
        plans = schedules(feature["count"]) if feature else {}
        require(plans == slate["plans"], "policy drift")
        if feature:
            bins["small" if feature["count"] <= 10 else "medium" if feature["count"] <= 40 else "large"] += 1
        n = len(slate["candidates"])
        rows = calls[pos:pos+n]
        pos += n
        require(len(rows) == n, "truncated calls")
        for i, row in enumerate(rows):
            require(key(row) == key(slate) and row["id"] == i and row["seq"] == i+1
                    and row["node"] == slate["node"] == 0, "call join")
            require(0 <= row["lean_s"] <= row["search_s"] and row["verification_s"] >= 0, "clock")
            require(row["claimed"] == (row["kind"] == "closer"), "closure")
            if row["claimed"]:
                require(row["verification_s"] > 0 and
                        (type(row["verified"]) is bool or "verify_error" in row), "verification")
            else:
                require(row["verified"] is None and row["verification_s"] == 0, "spurious verification")
            if row["observed"]:
                require(row["called"] and row["stats"]["run"] == 1 and row["epoch"] == row["epoch_after"]
                        and row["feedback"] is not None and row["applicable"] == (row["kind"] != "error"),
                        "outcome integrity")
            kinds[row["kind"]] += 1
        require(result["complete"] == all(r["observed"] for r in rows), "completion")
        require(result["policies"] == replay(plans, rows), "policy replay")
        for arm, policy in result["policies"].items():
            arms[arm].update(roots=1, calls=policy["calls"], observed=int(policy["observed"]))
    require(len(calls) == pos, "unmatched calls")
    for name in ("lean_s", "search_s", "verification_s"):
        require(abs(sum(row[name] for row in calls)-totals[name]) < 1e-5, name)
    require(sum(r["complete"] for r in results) == sum(f["complete"] for f in files), "file totals")
    require(totals["file_s"] >= sum(totals[k] for k in
            ("startup_s","sidecar_s","setup_s","planning_s","probe_s","search_s","verification_s")), "double charge")
    return dict(declarations=len(planned), files=len(files), complete_roots=sum(r["complete"] for r in results),
                candidates=pos, attempted=sum(r["called"] for r in calls), outcomes=dict(kinds),
                verifications=sum(r["claimed"] for r in calls), accepted=sum(r["verified"] is True for r in calls),
                rejected=sum(r["verified"] is False for r in calls), setup_status=dict(Counter(r["status"] for r in setup)),
                setup_epoch_changes=sum(r["epoch_changes"] for r in setup),
                probe_calls=sum(len(r["probes"]) for r in results), bins=dict(bins),
                feature_inner_s=sum(r["feature"]["ns"] for r in slates if r["feature"])/1e9,
                clocks=dict(totals), arm_accounting=dict(arms))


if __name__ == "__main__":
    print(json.dumps(validate(Path(sys.argv[1])), indent=2))
