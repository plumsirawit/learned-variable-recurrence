"""Private two-column review copy, verified against the pinned ExactOverlaps audit."""

import json
from pathlib import Path
import sys

from . import formalmath_overlap_evidence as ev
from .formalmath_overlap_evidence import (
    ov,
    loads,
    guard,
    require,
    t,
    PRIVATE,
    pin,
    sha,
    reserve,
    immutable,
)
from .formalmath_projection import read

EVIDENCE = "46f0aeb81527d371976f3d55847937d6c254ad0b09f397d15d537944df102fd6"


def project():
    guard()
    evidence = read("fm_overlap_evidence2.json", EVIDENCE)
    require(
        evidence["implementation"] == sha(Path(ev.__file__))
        and evidence["transport"] == ev.TRANSPORT
        and evidence["replay"] == ev.REPLAY
    )
    doc = read("fm_overlap_replay1.json", ev.REPLAY)
    require(
        doc["finished"]
        and doc["passed"] == doc["sample_size"] == 27
        and doc["outcomes"] == {"ok": 16}
    )
    cache = PRIVATE / ("fm-overlap-replay-" + doc["engine"])
    results = t.read(cache, "results-" + doc["receipt"] + ".json")
    require(pin(results) == doc["receipt"])
    sample = loads(results)
    require(len(sample) == 16 and sum(v["passed"] for v in sample.values()) == 27)
    for result in sample.values():
        require(result["status"] == "ok" and result["passed"] == result["submitted"])
        h = result["receipt"]["output"]
        require(pin(t.read(cache, h)) == h)
    package = PRIVATE / ("fm-overlap-" + doc["package"])
    require(ov.recount(package, doc["package"]) == doc["counts"])
    src, _ = ev.packets()
    meta = loads(t.read(package, "provenance.json"))
    license_text = t.read(package, "LICENSE")
    require(
        license_text == src["root_grant"]["text"].encode()
        and pin(license_text) == ov.review.g.e.c.MIT
    )
    formal = []
    members = []
    families = {}
    ov.join.s.guard()
    for label in ev.LABELS[::2]:
        for name in (label, "source_" + label):
            for copy in ov.join.s.paths(name):
                for component in ("manifest.json", "direct.jsonl", "ancestry.jsonl"):
                    require(
                        t.read(copy, component)
                        == t.read(package, name + "-" + component)
                    )
        for _, uid, x, y in map(
            loads, t.read(package, label + "-direct.jsonl").splitlines()
        ):
            guard()
            v = meta[uid]
            original = src["source_files"][v["path"]]
            require(
                original["source_sha256"] == v["source"]
                and original["license"] == "MIT"
            )
            require(
                v["attribution"]
                and v["attribution"] == original["attribution"]
                and original["notice"] == v["notice"]
                and v["modification"]
            )
            require(
                v["cohort"] == label
                and pin((x + y).encode()) == uid
                and ov.join.s.formal(x)
                and ov.join.s.formal(y)
            )
            members.append(
                dict(
                    row=len(formal),
                    family=families.setdefault(v["family"], len(families)),
                    sha256=uid,
                    file=v["path"],
                    source_sha256=v["source"],
                    offsets=v["offsets"],
                    attribution=v["attribution"],
                    notice=v["notice"],
                    modification=v["modification"],
                )
            )
            formal.append(dict(statement=x, proof=y))
    require(
        len(formal) == len(families) == len({r["statement"] for r in formal}) == 195
    )
    rights = dict(
        origin=loads(t.read(package, "package.json"))["origin"],
        revision=ov.join.SOURCE,
        license="MIT",
        teacher="none reported for these upstream records",
        transformation="Verbatim Lean declaration slices split immediately after :=, serialized as UTF-8 JSON lines.",
        environment="Lean 4.29.0",
        split="train",
        members=members,
    )
    files = {
        "train.jsonl": b"".join(ov.encode(v) + b"\n" for v in formal),
        "LICENSE": license_text,
        "attribution.json": ov.encode(rights),
    }
    manifest = dict(
        schema="formal-math/statement-proof-1",
        files={k: pin(v) for k, v in files.items()},
        rights="GREEN candidate under source terms, final review pending",
        release=False,
        training=False,
        uses=[],
    )
    files["manifest.json"] = ov.encode(manifest)
    return files, formal, rights, doc["counts"]


def build(label):
    files, formal, rights, counts = project()
    digest = pin(files["manifest.json"])
    folder = t.directory(PRIVATE, "fm-overlap-projection-" + digest)
    fresh = PRIVATE / ("fm-overlap-projection-check-" + label)
    fresh.mkdir(mode=0o700)
    for name, raw in files.items():
        guard()
        immutable(folder / name, raw)
        immutable(fresh / name, t.read(folder, name))
    for base in (folder, fresh):
        require({p.name for p in base.iterdir()} == files.keys())
        require(pin(t.read(base, "manifest.json")) == digest)
        for name, h in loads(t.read(base, "manifest.json"))["files"].items():
            require(pin(t.read(base, name)) == h)
        rows = list(map(loads, t.read(base, "train.jsonl").splitlines()))
        index = loads(t.read(base, "attribution.json"))
        require(rows == formal and index == rights)
        for i, (row, member) in enumerate(zip(rows, index["members"], strict=True)):
            require(member["row"] == i and set(row) == {"statement", "proof"})
            require(pin((row["statement"] + row["proof"]).encode()) == member["sha256"])
    guard()
    return dict(
        implementation=sha(Path(__file__)),
        manifest=digest,
        source=ov.join.SOURCE,
        evidence=EVIDENCE,
        replay=ev.REPLAY,
        files=len(files),
        bytes=sum(map(len, files.values())),
        counts=counts,
        tactic_pairs=0,
        transitions=0,
        split="train",
        engineering_review="GREEN under original source terms",
        final_rights_review="pending",
        redistribution_cleared=0,
        new_admissions=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = ov.OUT / ("fm_overlap_projection" + label + ".json")
    require(not target.exists())
    with reserve("eo_overlapproject", 95, 2):
        immutable(
            target, (json.dumps(build(label), sort_keys=True, indent=2) + "\n").encode()
        )
