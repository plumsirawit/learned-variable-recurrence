"""Local reference computed from trusted, positively reviewed D2 source only. No incoming code."""

from pathlib import Path
import json
import sys

from .corpus import sha
from .f2_scan import REPORT
from .f2_scan import F, read
from .frontier import check, digest, inputs, MANIFEST, W
from .release import stamp, authorize
from .release_audit import REV, LICENSE, write
from .replay import run, runtime, accepted

MEMBERSHIP = "1e010e978e119ef78715a1d02275ea03a52648a717e7b3111f4d80e9cfd765b8"


def reviewed(base, use):
    # The first direct pack has been withdrawn. Pin the replacement independently.
    pin = "7e5c9deed78dad711ae8de38bd6b51e451a177a188cd9d14347a106a85d49d3f"
    current = json.loads((REPORT.parent / "night/sources3.json").read_bytes())
    if current["lineage_sha256"] != pin or sha(base / "lineage.json") != pin:
        raise ValueError("unrecognized lineage")
    obj = json.loads((base / "lineage.json").read_bytes())
    graph = obj["lineage"]
    root = obj["direct"]
    authorize(graph, root, use)
    node = graph[root]
    parent = graph[node["parents"][0]]
    for file, value in [
        ("direct.jsonl", node["sha256"]),
        ("direct-parents.json", parent["sha256"]),
        ("direct-notices.json", parent["attribution"]),
        ("grants.json", parent["grants"]),
    ]:
        if sha(base / file) != value:
            raise ValueError("rights evidence changed")
    return obj


def review(base):
    check()
    graph = reviewed(base, "supervision")
    runtime()
    membership = F / "positive-core-ids.json"
    if sha(membership) != MEMBERSHIP or sha(W / "runtime/LICENSE") != LICENSE:
        raise ValueError("wrong positive set")
    authorized = json.loads((base / "direct-parents.json").read_bytes())
    notices = json.loads((base / "direct-notices.json").read_bytes())
    sample = json.loads(membership.read_bytes())
    pins = inputs(MANIFEST)
    items = {}
    for r in sample["parents"]:
        uid = r["declaration_sha256"]
        p = r["path"]
        if (
            authorized[uid]["path"] != p
            or authorized[uid]["role"] != "sft"
            or notices[p]["decision"] != "GREEN"
        ):
            raise ValueError("not admitted")
        i = next(i for i, (path, oid, _) in enumerate(pins) if p == path and oid == r["blob"])
        source = read(F / "input" / f"{i:04}.json", pins)
        rec = next(t for t in source["decls"] if t["id"] == uid)
        x, y, name = rec["head"], rec["body"], rec["name"]
        if (
            rec["line"] != r["line"]
            or digest(x + y) != uid
            or y != " by tauto"
            or digest(x) != r["header_sha256"]
            or digest(y) != r["body_sha256"]
        ):
            raise ValueError("declaration drift")
        prefix = "".join(source["raw"].splitlines(True)[: rec["line"] - 1])
        checks = {}
        for tag, ctx, term in [
            ("original", prefix, y),
            ("alternative", prefix, " by grind"),
            ("core", "", " by grind"),
        ]:
            for suffix in ("", "_track_e_fresh"):
                target = name + suffix
                h = x.replace("theorem " + name + " ", "theorem " + target + " ", 1)
                script = ctx + h + term + f"\n#print axioms {target}\n#check {target}\n"
                status, log = run(script)
                if status["status"] != "clean" or not accepted(log, target):
                    raise ValueError("replay")
                ax = ["propext", "Classical.choice", "Quot.sound"]
                expected = (
                    f"'{target}' depends on axioms: [{', '.join(ax)}]\n"
                    + h.removeprefix("theorem ").removesuffix(" :=")
                    + "\n"
                )
                if log != expected:
                    raise ValueError("target or axioms")
                checks[tag + ("_fresh" if suffix else "")] = dict(
                    name=target, source_sha256=digest(script), output=log, axioms=ax
                )
        items[uid] = dict(
            parent=r,
            prompt=x + " ",
            target="by grind",
            name=name,
            prefix=prefix,
            checks=stamp(checks),
        )
    lock = W / "runtime/lake-manifest.json"
    return dict(
        membership=MEMBERSHIP,
        local_parent=graph["direct"],
        revision=REV,
        grant=LICENSE,
        file_sha256=digest(source["raw"]),
        notice=notices[p]["notice"],
        dependencies={r["name"]: r["rev"] for r in json.loads(lock.read_bytes())["packages"]},
        lock=sha(lock),
        items=items,
    )


if __name__ == "__main__":
    result = review(Path(sys.argv[1]))
    print(write(Path(sys.argv[2]), result))
