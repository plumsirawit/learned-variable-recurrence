"""Reconcile native dependency inventories with immutable compiled-owner outputs."""
from collections import Counter
import json
from pathlib import Path
from . import owner91 as owner, replay88 as replay, transport as t
from .digest_offer import check, pin, encode

PINS = {
    "n": "d4b3bcf24b2aa943cd14968536e102895bae219a30966656c4adaf537753b74e",
    "g": "3483fd16a17c8825862d812b9878f61072baf54bd1f21abfd5280e8cd75ad500"
}


def audit(private, guard, lane):
    guard()
    raw = (replay.audit.rec.ROOT / f"owner91{lane}.json").read_bytes()
    check(pin(raw) == PINS[lane])
    report = json.loads(raw)
    project = report["project"]
    check(report["worker"] == pin(Path(owner.__file__).read_bytes()))
    prev, ids = owner.paired(private, guard, project)
    check(len(ids) == report["matched"] == report["submitted"] and not report["uses"])
    check(pin(t.read(private, f"summary91-{lane}.json")) == report["summary"])
    root, built, inventory, origin = replay.library(private, guard, project)
    check(inventory == prev["inventory"])
    folder = t.private(private / ("owners-" + report["key"]))
    raw = t.read(folder, "owners-" + report["receipt"] + ".json")
    check(pin(raw) == report["receipt"])
    items = json.loads(raw)
    check(report["files"] == {"completed":len(items)})
    closure = set()
    for path, item in items.items():
        guard()
        check(path in built and "failure" not in item and item["ok"])
        output = t.read(folder, item["output"])
        check(pin(output) == item["output"] and output.endswith(b"COMPLETE\n"))
        (modules,) = [json.loads(s[8:]) for s in output.splitlines() if s.startswith(b"IMPORTS ")]
        check(pin(encode(sorted(modules))) == item["imports"])
        paths = {m.replace(".", "/") + ".lean" for m in modules if m.split(".")[0] == project}
        check(paths == set(item["native"]) and path in paths and paths <= built.keys())
        for uid in item["ok"]:
            ids.remove(uid)
        closure.update(paths)
    check(not ids)
    rec = replay.audit.rec
    if lane == "g":
        header = (rec.ROOT / "rights88.json").read_bytes()
        check(pin(header) == replay.RIGHTS)
        review = json.loads(header)
        evidence = private / ("geometry-rights88-" + pin(encode([review["review"], review["reviewer"]])))
        index = t.read(evidence, "index.json")
        check(pin(index) == review["index"])
        db = json.loads(index)
        ancestry = review["index"]
    else:
        evidence = rec.inventory(private, guard, 3)
        db = evidence["required_source_records"]
        ancestry = pin(encode(db))
    counts = Counter()
    for path in sorted(closure):
        guard()
        source = built[path]["source"]
        check(pin(t.read(origin, source, 4 << 20)) == source)
        if path not in db:
            counts["missing"] += 1
            continue
        row = db[path]
        check(not row["uses"])
        if lane == "g":
            check(row["source"] == source and row["local"] and row["status"] in
                  ("explicit", "supplement", "inherited"))
            check(row["compiled"] == built[path]["files"][Path(path).with_suffix(".olean").name])
            counts[row["status"]] += 1
        else:
            check(row["source_sha256"] == source and row["module"] == path[:-5].replace("/", "."))
            counts["source_match_only"] += 1
    guard()
    return dict(project=project, owner=PINS[lane], imports=pin(encode(sorted(closure))),
                modules=len(closure), review=ancestry, counts=dict(counts), identities=report["matched"],
                worker=pin(Path(__file__).read_bytes()), uses=[], admitted=0,
                training_authorization=False, release=False)
