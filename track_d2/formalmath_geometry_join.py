"""Audit four existing DifferentialGeometry role pairs. No new admission or release."""

from collections import Counter, defaultdict
import json, lzma, sys
from pathlib import Path
from tokenizers import Tokenizer
from . import formalmath_combined as combined
from .formalmath_combined import (
    guard,
    PRIVATE,
    require,
    OUT,
    reserve,
    pin,
    encode,
    immutable,
    sha,
    t,
    store,
    loads,
)
from .shards import HEADER

from .formalmath_research_join import stored
from .formalmath_overlap_evidence import git_blob

RECEIPT = "66f9e3965e1685cd7830c7f9baef953a29f46427665c74a730b16344127a040d"
LABELS = [
    "differentialbreadth",
    *("privaterecovergeometry" + k for k in ("native", "scale", "volume")),
]


def packets():
    raw = t.read(PRIVATE / "direct22" / "receipts", "fm-pending-23.json")
    require(pin(raw) == RECEIPT)
    transports = loads(raw)
    objects, cache = stored(transports["geometry4"])
    require(len(objects) == 4 and sum(v["bytes"] for v in objects.values()) == 2876366)
    docs = {}
    for h, v in objects.items():
        if not v["path"].endswith("/manifest.json"):
            continue
        raw = cache(h, v["bytes"])
        require(pin(raw) == h)
        m = loads(raw)
        require(
            m["schema"] == "track-e/evidence-1"
            and v["path"] == m["batch_id"] + "/manifest.json"
            and m["training_authorization"] is False
            and not m["uses"]
        )
        require(m["cohorts"] == [p + s for s in LABELS for p in ("", "source_")])
        (f,) = m["files"]
        key = f["sha256"]
        require(objects[key]["path"] == m["batch_id"] + "/" + t.component(f["path"]))
        compressed = cache(key, f["bytes"])
        require(pin(compressed) == key and len(compressed) == f["bytes"])
        dec = lzma.LZMADecompressor(memlimit=128 << 20)
        data = dec.decompress(compressed, max_length=24 << 20)
        require(
            dec.eof
            and not dec.unused_data
            and pin(data) == f["uncompressed_sha256"]
            and len(data) == f["uncompressed_bytes"]
        )
        doc = loads(data)
        require(
            doc["training_authorization"] is doc["release_approved"] is False
            and not doc["uses"]
        )
        docs[doc["schema"]] = (doc, h, key)
    src, h, key = docs["track-e/formalmath-geometry-native-preflight-1"]
    deps = docs["track-e/formalmath-geometry-native-dependency-packet-1"][0]
    require(len(docs) == 2 and src["root_grant"]["license"] == "Apache-2.0")
    for field in ("root_grant", "root_notice"):
        evidence = src[field]
        text = evidence["text"].encode()
        require(
            pin(text) == evidence["sha256"] and git_blob(text) == evidence["git_blob"]
        )
    require(deps["source_manifest"] == h and deps["source_packet"] == key)
    require(
        src["frozen_register"] == combined.ie.REGISTER
        and src["frozen_snapshot"] == combined.oe.SNAPSHOT
    )
    require(deps["cross_source_parent"] in stored(transports["classfield4"])[0])
    require(len(deps["module_source_and_compiled_edges"]) == 7575)
    return src


def frozen(label, m, offer, parents, tok):
    left, right = store.paths(label)
    require(
        all(
            t.read(left, k) == t.read(right, k)
            for k in ("manifest.json", "direct.jsonl", "ancestry.jsonl", "audit.json")
        )
    )
    require(
        pin(t.read(left, "audit.json")) == offer["audit"]
        and offer["license"] == "Apache-2.0"
    )
    i = parents.index(store.OFFERS[label]["pin"])
    data = bytearray()
    count = 0
    answer = 0
    role = "source" if label.startswith("source_") else "whole"
    for _, batch in store.stream(left / "direct.jsonl", i, tok, m["controls"], 0):
        for typ, uid, body, start in batch:
            require(typ == role)
            data.extend(HEADER.pack(len(body) // 2, start))
            data.extend(body)
            count += 1
            if start:
                answer += len(body) // 2 - start - 1
    for name in (store.FRESH, store.STAGED):
        root = store.private(store.ROOT / name)
        raw = t.read(root, combined.oe.SNAPSHOT)
        require(pin(raw) == combined.oe.SNAPSHOT)
        pack = loads(raw)
        require(
            pack["parents"] == parents and pack["config"]["tokenizer"] == m["tokenizer"]
        )
        chunks = [v for v in pack["chunks"] if v[0] == i]
        require(
            chunks == [[i, role, pin(data), count]] and t.read(root, pin(data)) == data
        )
    rows = list(map(loads, t.read(left, "direct.jsonl").splitlines()))
    require(len(rows) == count == offer["admitted"])
    return rows, (
        answer if role == "whole" else len(data) // 2 - count * (HEADER.size // 2 + 1)
    )


def run():
    guard()
    src = packets()
    records = src["candidate_records"]
    require(len(records) == 5746 and len(src["source_files"]) == 866)
    require(set(src["cohorts"]) == set(LABELS))
    m, offers = store.verified()
    tok = Tokenizer.from_file(str(store.BASE / "tokenizer.json"))
    parents = [
        store.screened_verify.CURRENT,
        *(v["pin"] for v in store.OFFERS.values()),
    ]
    seen = set()
    totals = Counter()
    keys = set()
    for label in LABELS:
        guard()
        cohort = src["cohorts"][label]
        require(not cohort["uses"] and cohort["consumer_frozen_membership_required"])
        index = defaultdict(list)
        for k in cohort["candidates"]:
            item = records[k]
            file = src["source_files"][item["source_path"]]
            require(
                k == item["key"]
                and k not in keys
                and not item["uses"]
                and not file["uses"]
            )
            require(
                file["source_sha256"] == item["source_sha256"]
                and file["git_blob"] == item["source_git_blob"]
                and file["license"] == "Apache-2.0"
            )
            keys.add(k)
            index[item["declaration_sha256"]].append(item)
        secondary = "source_" + label
        for role, name in [("source", secondary), ("proof", label)]:
            require(
                offers[name]["offer"]
                in {v["manifest_sha256"] for v in cohort["role_manifests"][role]}
            )
        whole, answer = frozen(label, m, offers[label], parents, tok)
        dense, content = frozen(secondary, m, offers[secondary], parents, tok)
        require(
            {(u, x + y) for _, u, x, y in whole}
            == {(u, x) for _, u, x, y in dense if not y}
            and len(whole) == len(dense)
        )
        for _, u, x, y in whole:
            require(u not in seen and x.endswith(":=") and pin((x + y).encode()) == u)
            seen.add(u)
            matches = [
                z
                for z in index[u]
                if z["statement_sha256"] == pin(x[:-2].encode())
                and z["proof_sha256"] == pin(y.encode())
            ]
            require(matches)
            totals[
                (
                    "unique_source_match"
                    if len(matches) == 1
                    else "multiple_source_matches"
                )
            ] += 1
        totals.update(
            proofs=len(whole),
            answer_bpe=answer,
            dense_bpe=content,
            selected=offers[label]["retained"],
        )
    require(keys == records.keys() and len(seen) == totals["proofs"])
    require(totals["proofs"] == 668)
    guard()
    return dict(
        implementation=sha(Path(__file__)),
        handoff=RECEIPT,
        candidates=len(keys),
        counts=totals,
        dependency_review_pending=True,
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = OUT / ("fm_geometry_join" + label + ".json")
    require(not target.exists())
    with reserve("eo_geojoin", 155, 2):
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
