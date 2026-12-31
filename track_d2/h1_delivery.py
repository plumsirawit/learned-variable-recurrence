"""FM01-H1 private review copy only. Leave both source builds unchanged."""

from pathlib import Path
from collections import Counter
import sys
from . import formalmath_three as fm
from .formalmath_three import (
    OUT,
    PRIVATE,
    require,
    t,
    guard,
    sha,
    loads,
    pin,
    store,
    reserve,
)
from .delivery import package

PIN = "b360066bf24ae1b95254beb087700bfae59998a3cf816659bd2f608e43467def"
VOCAB = "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"
SAMPLES = (
    ("infinitary", "fm_replay2", "fm-proof-", 23),
    ("overlaps", "fm_overlap_replay1", "fm-overlap-replay-", 27),
    ("research", "fm_research_replay1", "fm-research-replay-", 21),
)


def build():
    guard()
    store.guard()
    raw = (OUT / "fm_three1.json").read_bytes()
    require(pin(raw) == PIN)
    doc = loads(raw)
    require(doc["implementation"] == sha(Path(fm.__file__)))
    folder = t.private(PRIVATE / ("fm-three-" + doc["manifest"]))
    manifest = t.read(folder, "manifest.json")
    require(pin(manifest) == doc["manifest"])
    files = {"manifest.json": manifest}
    for name, h in loads(manifest)["files"].items():
        data = t.read(folder, name)
        require(pin(data) == h)
        files[name] = data
    require(
        len(files) == doc["files"] == 11
        and sum(map(len, files.values())) == doc["bytes"] == 1410545
    )
    vocab = t.read(store.BASE, "tokenizer.json")
    require(pin(vocab) == VOCAB)
    for parent in (folder, t.private(PRIVATE / "fm-three-check-1")):
        result = fm.reload(parent, files, vocab)
        require(all(doc[k] == v for k, v in result.items()))
    entries = {"review/" + name: v for name, v in files.items()}
    entries.update({"evidence/tokenizer.json": vocab, "evidence/fm_three1.json": raw})
    for stem, report, prefix, expected in SAMPLES:
        guard()
        first = stem == "infinitary"
        side = loads(files[stem + "-attribution.json"])
        record = (OUT / (report + ".json")).read_bytes()
        require(pin(record) == side["replay"])
        doc2 = loads(record)
        require(
            doc2["passed"] == expected and doc2["unmatched"] == doc2["pending"] == 0
        )
        cache = t.private(PRIVATE / (prefix + doc2["key" if first else "engine"]))
        packet = t.read(
            cache, ("sample-" if first else "results-") + doc2["receipt"] + ".json"
        )
        require(pin(packet) == doc2["receipt"])
        checks = Counter(
            (m["fresh_check"]["request"], m["fresh_check"]["output"])
            for m in side["members"]
            if m["fresh_check"]
        )
        require(sum(checks.values()) == expected)
        for rec in loads(packet).values():
            proof = rec["evidence" if first else "receipt"]
            h = proof["output"]
            require(
                rec["status"] == "ok"
                and checks.pop((proof["request"], h))
                == rec["passed"]
                == rec["total" if first else "submitted"]
            )
            output = t.read(cache, h)
            lines = output.splitlines()
            require(
                pin(output) == h
                and lines[-1] == b"COMPLETE"
                and len(lines) == rec["passed"] + 1
            )
            for line in lines[:-1]:
                require(line.startswith(b"CHECKED ") and len(loads(line[8:])) == 4)
            entries["evidence/checked/" + h + ".txt"] = output
        require(not checks)
        entries["evidence/" + report + ".json"] = record
        entries["evidence/" + stem + "-verification.json"] = packet
    store.guard()
    return entries, dict(
        scope="private-review-only",
        review_manifest=doc["manifest"],
        counts=doc["counts"],
        tokenizer=VOCAB,
        redistribution_cleared=0,
        roles=[],
        new_admissions=0,
    )


if __name__ == "__main__":
    (batch,) = sys.argv[1:]
    require(batch.startswith("FM01-H1-Z-REVIEW-"))
    with reserve("eo_h1package", 60, 1):
        package(batch, "review.zip", *build())
