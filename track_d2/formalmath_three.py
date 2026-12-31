"""Private three-source review. Preserve the two-source package and all grants."""

from collections import Counter
import json
from pathlib import Path
import sys
from tokenizers import Tokenizer

from . import formalmath_research_join as research_join
from . import formalmath_combined as two
from . import formalmath_research_replay as mr
from .formalmath_combined import (
    OUT,
    PRIVATE,
    encode,
    pin,
    sha,
    loads,
    t,
    store,
    guard,
    require,
    reserve,
    immutable,
    read,
)

BASE = "bf31fc014d9a482705584d156e8e244c6affa52a7c6c0f3128f78cd89a5a967f"
REPLAY = "410f7db56f87bcbf5b2199f256f181f1d365eb4ee8eddafc69a3ac8e75381b09"
TRAIN = "research-train.jsonl"
PATHS = [*two.PATHS.values(), TRAIN]


def assemble():
    guard()
    store.guard()
    base = read("fm_combined1.json", BASE)
    files, credits = two.assemble()
    require(pin(files["manifest.json"]) == base["manifest"])
    original = PRIVATE / ("fm-combined-" + base["manifest"])
    require(two.reload(original, files)["counts"] == base["counts"])
    files.pop("manifest.json")
    doc = read("fm_research_replay1.json", REPLAY)
    ev = read("fm_research_evidence1.json", mr.JOIN)
    require(
        ev["implementation"] == sha(Path(mr.evidence.__file__))
        and doc["join"] == mr.JOIN
    )
    require(
        doc["passed"] == doc["sample_size"] == 21
        and doc["outcomes"] == {"ok": 16}
        and doc["finished"]
    )
    folder = PRIVATE / ("fm-research-" + doc["package"])
    require(mr.recount(folder, doc["package"]) == doc["counts"])
    meta = loads(t.read(folder, "provenance.json"))
    plan = loads(t.read(folder, "package.json"))
    require(
        plan["revision"] == mr.REV
        and plan["library"] == mr.BUILDS
        and plan["teacher"] is None
    )
    require(
        plan["upstream_ai_assistance"] == credits["MathResearch"]
        and plan["license"] == "MIT"
    )
    cache = PRIVATE / ("fm-research-replay-" + doc["engine"])
    raw = t.read(cache, "results-" + doc["receipt"] + ".json")
    require(pin(raw) == doc["receipt"])
    sample = loads(raw)
    modules = Counter(v["path"].removeprefix("formal/") for v in meta.values())
    require(
        len(modules) == 699
        and sorted(modules, key=mr.ordering)[:16] == sorted(sample, key=mr.ordering)
    )
    for path, rec in sample.items():
        require(
            rec["status"] == "ok" and rec["passed"] == rec["submitted"] == modules[path]
        )
        h = rec["receipt"]["output"]
        require(pin(t.read(cache, h)) == h)
    license_text = t.read(folder, "LICENSE")
    require(pin(license_text) == mr.review.g.e.c.MIT)
    members = []
    formal = []
    for label in research_join.LABELS:
        for name in [label, "source_" + label]:
            for copy in store.paths(name):
                for part in ("manifest.json", "direct.jsonl", "ancestry.jsonl"):
                    require(t.read(copy, part) == t.read(folder, name + "-" + part))
        for typ, uid, x, y in map(
            loads, t.read(folder, label + "-direct.jsonl").splitlines()
        ):
            guard()
            v = meta.pop(uid)
            require(
                typ == "whole"
                and v["cohort"] == label
                and v["attribution"]
                and v["modification"]
            )
            require(
                pin((x + y).encode()) == uid and store.formal(x) and store.formal(y)
            )
            path = v["path"].removeprefix("formal/")
            members.append(
                dict(
                    row=len(formal),
                    sha256=uid,
                    file=v["path"],
                    source_sha256=v["source"],
                    offsets=v["offsets"],
                    attribution=v["attribution"],
                    notice=v["notice"],
                    modification=v["modification"],
                    original_receipt=v["receipt"],
                    fresh_check=sample[path]["receipt"] if path in sample else None,
                    family_key=v["family"],
                    structural=v["type_digest"],
                )
            )
            formal.append(dict(statement=x, proof=y))
    require(not meta and len(formal) == 1071)
    rights = {
        k: plan[k]
        for k in (
            "origin",
            "revision",
            "license",
            "teacher",
            "teacher_scope",
            "upstream_ai_assistance",
            "library",
            "split",
        )
    }
    rights.update(
        environment="Lean 4.29.0",
        terms={"research-LICENSE": pin(license_text)},
        transformation="Verbatim Lean declaration slices split after := in UTF-8 JSON lines.",
        replay=REPLAY,
        evidence=mr.JOIN,
        data=TRAIN,
        members=members,
    )
    files.update(
        {
            TRAIN: b"".join(encode(r) + b"\n" for r in formal),
            "research-LICENSE": license_text,
            "research-attribution.json": encode(rights),
        }
    )
    files["manifest.json"] = encode(
        dict(
            schema="formal-math/private-review-3",
            parents=[BASE, REPLAY],
            data_files={"train": PATHS},
            files={k: pin(v) for k, v in files.items()},
            split="train",
            training=False,
            release=False,
            uses=[],
        )
    )
    return files, t.read(folder, "tokenizer.json")


def reload(folder, files, vocab):
    guard()
    require({p.name for p in folder.iterdir()} == files.keys())
    require(all(t.read(folder, k) == v for k, v in files.items()))
    manifest = loads(t.read(folder, "manifest.json"))
    require(
        manifest["data_files"] == {"train": PATHS}
        and not manifest["uses"]
        and not manifest["training"]
        and not manifest["release"]
    )
    require(vocab == t.read(store.BASE, "tokenizer.json"))
    tokenizer = Tokenizer.from_str(vocab.decode())
    totals = Counter()
    seen = {}
    cross = Counter()
    for path in PATHS:
        stem = path.split("-")[0]
        rights = loads(t.read(folder, stem + "-attribution.json"))
        require(
            rights["data"] == path
            and rights["teacher"] is None
            and rights["split"] == "train"
        )
        for k, h in rights["terms"].items():
            require(k.startswith(stem + "-") and pin(t.read(folder, k)) == h)
        keys = {
            k: set()
            for k in (
                "statement",
                "proof_body",
                "pair",
                "recorded_family",
                "structural_family",
            )
        }
        rows = map(loads, t.read(folder, path).splitlines())
        for i, (row, v) in enumerate(zip(rows, rights["members"], strict=True)):
            require(
                v["row"] == i
                and set(row) == {"statement", "proof"}
                and v["attribution"]
                and v["modification"]
            )
            x, y = row["statement"], row["proof"]
            require(
                pin((x + y).encode()) == v["sha256"]
                and store.formal(x)
                and store.formal(y)
            )
            require(len(v["original_receipt"]) == 64 and len(v["source_sha256"]) == 64)
            if v["fresh_check"]:
                require(set(v["fresh_check"]) == {"request", "output"})
            totals["fresh" if v["fresh_check"] else "historical_only"] += 1
            totals.update(
                rows=1,
                dense_bpe=len(tokenizer.encode(x + y).ids),
                answer_bpe=len(tokenizer.encode(y).ids),
            )
            for k, value in zip(
                keys, (x, y, (x, y), v["family_key"], v["structural"]), strict=True
            ):
                keys[k].add(value)
        for k, vals in keys.items():
            prev = seen.setdefault(k, set())
            cross[k] += len(prev & vals)
            prev.update(vals)
    require(
        totals
        == dict(
            rows=1289,
            fresh=71,
            historical_only=1218,
            dense_bpe=134260,
            answer_bpe=64830,
        )
    )
    return dict(
        counts=totals, distinct={k: len(v) for k, v in seen.items()}, cross_source=cross
    )


def run(label):
    files, vocab = assemble()
    digest = pin(files["manifest.json"])
    original = t.directory(PRIVATE, "fm-three-" + digest)
    fresh = PRIVATE / ("fm-three-check-" + label)
    fresh.mkdir(mode=0o700)
    for k, v in files.items():
        guard()
        immutable(original / k, v)
        immutable(fresh / k, t.read(original, k))
    result = reload(fresh, files, vocab)
    require(reload(original, files, vocab) == result)
    guard()
    store.guard()
    return dict(
        **result,
        manifest=digest,
        parents=[BASE, REPLAY],
        implementation=sha(Path(__file__)),
        files=len(files),
        bytes=sum(map(len, files.values())),
        split="train",
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[]
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = OUT / ("fm_three" + label + ".json")
    require(not target.exists())
    with reserve("eo_fmthree", 95, 2):
        immutable(
            target, (json.dumps(run(label), sort_keys=True, indent=2) + "\n").encode()
        )
