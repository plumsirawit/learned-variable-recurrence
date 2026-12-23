"""Private training-only data projection for release review. No upload or training."""

import json
from pathlib import Path
import sys

from . import formalmath_evidence as ev
from .formalmath_subset import (
    OUT,
    PROOF,
    PROJECT,
    REV,
    PRIVATE,
    guard,
    reserve,
    require,
    sha,
    pin,
    encode,
    t,
    immutable,
)

EVIDENCE = "e277de29dbd7b3e5f2596cf314f20116cee2a6db8a0c6a597ab6d3a33e56982b"
REPLAY = "f523ee7bac3c764a389784cb5aedb342a4e1857efe3831182bf018a80792614c"


def read(name, digest):
    data = (OUT / name).read_bytes()
    require(pin(data) == digest)
    return ev.loads(data)


def project():
    guard()
    require(read("fm_evidence1.json", EVIDENCE) == ev.verify())
    proof = read("fm_replay2.json", REPLAY)
    require(
        proof["export"] == ev.fr.EXPORT and proof["pending"] == proof["unmatched"] == 0
    )
    require(
        proof["submitted"] == proof["passed"] == 23 and proof["modules"] == {"ok": 13}
    )
    results = t.read(
        PRIVATE / ("fm-proof-" + proof["key"]), "sample-" + proof["receipt"] + ".json"
    )
    require(pin(results) == proof["receipt"])
    files, plan, tasks = ev.fm.bind()
    require(pin(encode(plan)) == read("fm_export3.json", ev.fr.EXPORT)["package"])
    require(ev.loads(results).keys() == tasks.keys())
    src, _ = ev.packets()
    modules = {v["path"]: v for v in src["source_modules"].values()}
    meta = ev.loads(files["provenance.json"])
    ancestry = {
        u: eid
        for u, eid, _, _ in map(ev.loads, files[PROOF + "-ancestry.jsonl"].splitlines())
    }
    numbers = {}
    formal = []
    provenance = []
    statements = set()
    for _, uid, x, y in map(ev.loads, files[PROOF + "-direct.jsonl"].splitlines()):
        guard()
        reference = meta[ancestry[uid]]
        name = reference["path"]
        original = modules[name]
        file = original["file_review"]
        require(
            reference["source"] == original["source_sha256"]
            and file["attribution"] == reference["attribution"]
        )
        require(
            file["attribution"]
            and reference["modification"]
            and file["license"] == "Apache-2.0"
        )
        require(original["notice_inherited"] or file["notice"])
        require(
            pin((x + y).encode()) == uid
            and ev.fm.store.formal(x)
            and ev.fm.store.formal(y)
        )
        # Only these two columns may be rendered as formal model input or targets.
        formal.append(dict(statement=x, proof=y))
        statements.add(x)
        family = numbers.setdefault(reference["family"], len(numbers))
        provenance.append(
            dict(
                row=len(formal) - 1,
                family=family,
                sha256=uid,
                file=name,
                source_sha256=reference["source"],
                offsets=reference["offsets"],
                attribution=reference["attribution"],
                notice=file["notice"],
                modification=reference["modification"],
            )
        )
    require(len(formal) == len(numbers) == len(statements) == 23)
    rights = dict(
        origin="https://github.com/EgoFakeFantasy/" + PROJECT,
        revision=REV,
        license="Apache-2.0",
        attribution=src["root_grant"]["attribution"],
        teacher="none reported for these upstream records",
        transformation="Verbatim declaration slices split immediately after :=, serialized as UTF-8 JSON lines.",
        environment="Lean 4.36.0",
        split="train",
        members=provenance,
    )
    payload = {
        "LICENSE": files["LICENSE"],
        "NOTICE": files["NOTICE"],
        "attribution.json": encode(rights),
        "train.jsonl": b"".join(encode(r) + b"\n" for r in formal),
    }
    manifest = dict(
        schema="formal-math/statement-proof-1",
        files={k: pin(v) for k, v in payload.items()},
        rights="GREEN candidate under source terms, final review pending",
        release=False,
        training=False,
        uses=[],
    )
    payload["manifest.json"] = encode(manifest)
    return payload, formal


def build(label):
    files, formal = project()
    digest = pin(files["manifest.json"])
    folder = t.directory(PRIVATE, "fm-projection-" + digest)
    copy = PRIVATE / ("fm-projection-check-" + label)
    copy.mkdir(mode=0o700)
    for name, raw in files.items():
        guard()
        immutable(folder / name, raw)
        immutable(copy / name, t.read(folder, name))
    for root in (folder, copy):
        require({p.name for p in root.iterdir()} == files.keys())
        require(pin(t.read(root, "manifest.json")) == digest)
        manifest = ev.loads(t.read(root, "manifest.json"))
        for name, h in manifest["files"].items():
            require(pin(t.read(root, name)) == h)
        rows = list(map(ev.loads, t.read(root, "train.jsonl").splitlines()))
        index = ev.loads(t.read(root, "attribution.json"))
        require(
            rows == formal and index["revision"] == REV and index["split"] == "train"
        )
        for i, (row, source) in enumerate(zip(rows, index["members"], strict=True)):
            require(source["row"] == i and set(row) == {"statement", "proof"})
            require(source["sha256"] == pin((row["statement"] + row["proof"]).encode()))
    guard()
    return dict(
        manifest=digest,
        source=REV,
        implementation=sha(Path(__file__)),
        evidence=EVIDENCE,
        replay=REPLAY,
        files=len(files),
        bytes=sum(map(len, files.values())),
        families=23,
        distinct_statements=23,
        proofs=23,
        dense_bpe=2387,
        answer_bpe=1174,
        tactic_pairs=0,
        transitions=0,
        split="train",
        engineering_review="GREEN under original source terms",
        final_rights_review="pending",
        public_release_authorized=False,
        new_admissions=0,
        training=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = OUT / ("fm_projection" + label + ".json")
    require(not dest.exists())
    with reserve("eo_fmprojection", 155, 2):
        result = build(label)
        with dest.open("x") as out:
            json.dump(result, out, indent=2, sort_keys=True)
            out.write("\n")
