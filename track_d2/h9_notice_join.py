"""Private incremental parent and source-rights index. No redistribution grants."""

import json
import sys
from pathlib import Path
from . import h9_register as reg
from .h9_trial_pack import s, v, t, pin, encode
from .shards import require
from .e_opt import OUT
from .native87 import guard, PRIVATE, sha
from .cpu_budget import reserve
from .custody_return import immutable

PIN = "c179d96f905618f8f9bb5fd1787417d6d603686c82858e4b6619ae854bfc49e3"


def audit():
    guard()
    raw = (OUT / "h9_candidate.json").read_bytes()
    require(pin(raw) == PIN)
    doc = json.loads(raw)
    require(doc == reg.audit())
    root = t.private(PRIVATE / "h9-views-1")
    manifest = json.loads(t.read(root, "manifest.json"))
    info = json.loads(t.read(PRIVATE / "h9-shadow-1", doc["snapshot"]))
    require(info["parents"][-1] == doc["parent"])
    parents = {}
    for label, pair in manifest["pairs"].items():
        guard()
        folder, hashes = v.link.w.packet(PRIVATE, pair["packet"], guard)
        (scope,) = [s for s in v.link.SCOPES if s[0] == label]
        source, pins = v.link.w.packet(PRIVATE, scope[4], guard)
        name = f"e-evidence-20261222-{label}-01"
        (c,) = v.link.ej.archive(
            source / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1
        )
        for review_id, review in c["source_reviews"].items():
            require(pin(encode(review)) == review_id)
            v.project_owner.notices(PRIVATE, v.link.b.GEO, review)
            require(pin(review["original_notice"].encode()) == review["notice_sha256"])
        for kind, role in [("original", "proof_supervision"), ("source", "source_lm")]:
            batch = f"e-{kind}-{label}-20261222-02"
            grant = pair["grants"][role]
            raw = t.read(folder, batch + ".rights.json")
            require(pin(raw) == grant["rights"] == hashes[batch + ".rights.json"])
            graph = json.loads(raw)
            batch_doc = t.read(folder / batch, "manifest.json")
            require(pin(batch_doc) == grant["manifest"])
            v.link.original_offer._grants(
                graph, json.loads(batch_doc), c, grant["manifest"], role, "Apache-2.0"
            )
            nodes = graph["nodes"]
            grantroot = nodes[graph["root"]]
            require(
                grantroot["sha256"] == grant["manifest"]
                and not grantroot["evidence"]["publication"]
            )
            sources = {}
            for key, node in nodes.items():
                require(
                    pin(encode(node)) == key
                    and node["uses"] == [role]
                    and node["review"] == "GREEN"
                )
                require(
                    not node["objections"]
                    and not node["unauthorized"]
                    and node["license"] == "Apache-2.0"
                )
                if node["role"] == "source":
                    e = node["evidence"]
                    src = e["review"]
                    require(e["source_id"] not in sources and src["teacher"] is None)
                    require(
                        src["review"]["attribution"]
                        and src["review"]["sha256"] == node["sha256"]
                    )
                    review = c["source_reviews"][e["source_review_sha256"]]
                    require(
                        src["revision"] == review["revision"]
                        and src["review"]
                        == review["files"][src["review"]["upstream_path"]]
                    )
                    sources[e["source_id"]] = (key, src, review)
            parents[batch] = (grant, sources)
    known = set()
    for path in [
        s.BASE / "direct.jsonl",
        *(s.paths(k)[0] / "direct.jsonl" for k in s.OFFERS),
    ]:
        guard()
        with path.open("rb") as f:
            known.update(uid for k, uid, _, _ in map(json.loads, f) if k == "whole")
    streams = [
        t.read(root, k + ".jsonl").splitlines()
        for k in ("proof_supervision", "source_lm")
    ]
    chosen, rows = [], []
    files = set()
    linked = set()
    for a, b in zip(*streams, strict=True):
        guard()
        uid = json.loads(a)[3]["original_sha256"]
        if uid in known:
            continue
        known.add(uid)
        chosen.append(uid)
        for raw in (a, b):
            batch, mid, ex, audit, receipt = json.loads(raw)
            grant, sources = parents[batch]
            key, src, review = sources[audit["source_id"]]
            f = src["review"]
            require(
                mid == grant["manifest"] and src["revision"] == audit["source_revision"]
            )
            require(f["upstream_path"] == audit["location"].split("#")[0])
            require(
                audit["original_sha256"] == uid
                and audit["receipt_sha256"] == pin(encode(receipt))
            )
            require(
                audit["teacher"] == "none"
                and review["license"]
                and review["original_notice"]
            )
            require(pin(review["original_notice"].encode()) == review["notice_sha256"])
            files.add(f["sha256"])
            linked.add(mid)
            rows.append(
                dict(
                    uid=uid,
                    batch=batch,
                    manifest=mid,
                    record=pin(raw),
                    role=audit["permitted_use"],
                    source=key,
                    rights=grant["rights"],
                    notice=review["notice_sha256"],
                    license=review["license"],
                    modification=pin(encode(src["modification"])),
                    attribution=pin(encode(f["attribution"])),
                    file=f["sha256"],
                    revision=src["revision"],
                    teacher=None,
                    receipt=audit["receipt_sha256"],
                    family=ex["family_id"],
                    redistribution="pending",
                )
            )
    require(pin(encode(chosen)) == doc["selected"] and len(chosen) == 1427)
    evidence = encode(
        dict(
            snapshot=doc["snapshot"],
            parent=doc["parent"],
            tokenizer=doc["tokenizer"],
            ancestry=doc["ancestry"],
            roles=doc["roles"],
            candidate=PIN,
            rows=rows,
        )
    )
    guard()
    digest = t.put(PRIVATE, "h9-notice-" + pin(evidence) + ".json", evidence)
    return dict(
        join=digest,
        candidate=PIN,
        parent=doc["parent"],
        snapshot=doc["snapshot"],
        internal_parents=len(info["parents"]),
        chunks=len(info["chunks"]),
        role_manifests=len(linked),
        roles={"proof_supervision": len(chosen), "source_lm": len(chosen)},
        distinct_source_files=len(files),
        linked_records=len(rows),
        missing_parent=0,
        missing_root_notice=0,
        rights_pending=len(chosen),
        redistribution_cleared=0,
        admitted=0,
        training=False,
        release=False,
        implementation=sha(Path(__file__)),
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    with reserve("eo_h9notice" + label, 100, 1):
        result = audit()
        guard()
        immutable(
            PRIVATE / ("h9-notice-aggregate-local-" + label + ".json"),
            (json.dumps(result, indent=2, sort_keys=True) + "\n").encode(),
        )
