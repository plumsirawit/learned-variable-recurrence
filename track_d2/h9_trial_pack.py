"""Private H9 pack sensitivity. Never modify either frozen store or the role registry."""

import json
import os
from pathlib import Path
import sys
from . import scale_store as s, shards
from .e_opt import OUT, STAGES, measure
from .native87 import guard, PRIVATE, sha
from .cpu_budget import reserve
from .shards import require
from .custody_return import immutable
from track_e import transport as t, h9_views as v
from track_e.digest_offer import pin, encode

BASE = "d30645f2163191db75fb98915383fb0b7a0fbe8c0e4d2bfde0fa5fa4e56590ff"
RECEIPT = "af88c30e647a693f4e5f25afc141608015912e846efc02c9a89e168c4d444512"


def role_rows():
    root = t.private(PRIVATE / "h9-views-1")
    receipt = (OUT / "h9_views1.json").read_bytes()
    require(pin(receipt) == RECEIPT)
    record = json.loads(receipt)
    require(record["consumer"] == sha(Path(v.__file__)))
    raw = t.read(root, "manifest.json")
    require(pin(raw) == record["manifest"])
    doc = json.loads(raw)
    require(doc["files"] == record["files"] and doc["counts"] == record["counts"])
    require(
        doc["license"] == "Apache-2.0"
        and doc["teacher"] is None
        and not doc["uses"]
        and not doc["training"]
        and not doc["release"]
    )
    require(doc["grants"] == v.link.BINDINGS and doc["paired"] == v.w.EVIDENCE)
    require(pin(encode(doc["pairs"])) == v.w.h9_outcomes.GRANTS)
    revoked = set(
        json.loads((v.link.hg.REPORT / "lineage.json").read_bytes()).get("revoked", [])
    )
    streams = []
    for role in ("proof_supervision", "source_lm"):
        data = t.read(root, role + ".jsonl")
        require(pin(data) == doc["files"][role])
        streams.append(data.splitlines())
    require(len(streams[0]) == doc["counts"]["ready_for_dedup"])
    seen = set()
    for a, b in zip(*streams, strict=True):
        guard()
        batch, proof_pin, *proof = json.loads(a)
        label = batch.split("-")[2]
        pair = doc["pairs"][label]
        require(pair["subset"] not in revoked and pair["packet"] not in revoked)
        require(
            batch == f"e-original-{label}-20261222-02"
            and proof_pin == pair["grants"]["proof_supervision"]["manifest"]
        )
        parent = pair["grants"]["source_lm"]["manifest"]
        require(parent not in revoked and proof_pin not in revoked)
        require(
            encode(
                [
                    f"e-source-{label}-20261222-02",
                    parent,
                    *v.link.source_lm.project(proof),
                ]
            )
            == b
        )
        ex, audit, _ = proof
        require(ex["example_id"] not in seen and audit["rights"] == "Apache-2.0")
        seen.add(ex["example_id"])
        x, y = ex["input_lean"], ex["target_lean"]
        uid = audit["original_sha256"]
        for row in (["source", uid, x + y, ""], ["whole", uid, x, y]):
            s.valid(row, 0)
            yield row


def build(label):
    with measure("base"):
        m, offers = s.verified()
        files = [
            s.BASE / "direct.jsonl",
            *(s.paths(k)[0] / "direct.jsonl" for k in offers),
        ]
        hashes = [m["records"], *(v["files"]["direct.jsonl"] for v in offers.values())]
        parents = [s.screened_verify.CURRENT, *(r["pin"] for r in s.OFFERS.values())]
        for store in (s.STAGED, s.FRESH):
            path = s.private(s.ROOT / store / BASE)
            require(sha(path) == BASE)
        ref = json.loads(path.read_bytes())
        config = ref["config"]
        require(
            ref["parents"] == parents
            and config["builder"] == sha(Path(s.__file__))
            and config["loader"] == sha(Path(shards.__file__))
        )
        require(
            config["tokenizer"] == m["tokenizer"]
            and config["controls"] == m["controls"]
            and config["separate_views"]
        )
        require(not config["training"] and not config["release"])
        tok = s.Tokenizer.from_file(str(s.BASE / "tokenizer.json"))
    with measure("role_check"):
        rows = list(role_rows())
        parent = pin(encode([RECEIPT, sha(Path(__file__)), pin(encode(rows))]))
    root = t.directory(PRIVATE, "h9-shadow-" + label)

    def blocks(i, offset):
        if i < len(files):
            yield from s.stream(files[i], i, tok, m["controls"], offset)
            require(sha(files[i]) == hashes[i])
        else:
            require(i == len(files) and offset % 2 == 0 and 0 <= offset <= len(rows))
            for j in range(offset, len(rows), 256):
                guard()
                packed = []
                for k, uid, ids, left, right in s.packed_batch(
                    tok, m["controls"], rows[j : j + 256]
                ):
                    require(len(ids) <= 4097)
                    packed.append(
                        (
                            k,
                            bytes.fromhex(uid),
                            s.np.asarray(ids, dtype="<u2").tobytes(),
                            left + 2 if right else 0,
                        )
                    )
                yield j + len(packed), packed

    with measure("prefix"):
        digest, doc = shards.append(root, config, parents, blocks, s.guard)
        require(digest == BASE and doc == ref)
    with measure("append"):
        digest, doc = shards.append(root, config, parents + [parent], blocks, s.guard)
        totals = doc["totals"][-1]
        require(totals["whole"]["records"] == totals["source"]["records"])
    with measure("readback"):
        counts = s.verify_read(root, digest, doc)
    with measure("unchanged"):
        require(
            shards.append(root, config, parents + [parent], blocks, s.guard)
            == (digest, doc)
        )
    return dict(
        base=BASE,
        receipt=RECEIPT,
        implementation=sha(Path(__file__)),
        parent=parent,
        shadow=digest,
        delta=totals,
        counts=counts,
        stages=STAGES,
        admitted=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    )
    with reserve("eo_h9shadow" + label, 385, 1):
        guard()
        with measure("total"):
            result = build(label)
        guard()
        immutable(
            OUT / ("h9_shadow" + label + ".json"),
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
