"""Pre-holdout accounting only. Bind each prospective study role to separate cursors."""

import json
import os
from . import scale_store, shards, supply_live
from .corpus import sha
from .shards import require


def project(doc, base, role, parent_ids):
    require(doc["config"]["training"] is False and doc["config"]["release"] is False)
    require(
        role in ("source", "whole") and parent_ids and len(set(parent_ids)) == len(parent_ids)
    )
    require(all(type(i) is int and 0 <= i < len(doc["parents"]) for i in parent_ids))
    require(all(doc["totals"][i][role]["records"] > 0 for i in parent_ids))
    chunks = [c for c in doc["chunks"] if c[0] in parent_ids and c[1] == role]
    require({c[0] for c in chunks} == set(parent_ids))
    return dict(
        version=doc["version"],
        config=dict(doc["config"], roles=[role]),
        root=base,
        parents=doc["parents"],
        selection=parent_ids,
        chunks=chunks,
        pre_holdout=True,
    )


def inspect(root):
    scale_store.guard()
    base = supply_live.SNAPSHOT
    require(sha(root / base) == base)
    doc = supply_live.load(root / base)
    require(
        doc["parents"]
        == [scale_store.screened_verify.CURRENT, *(r["pin"] for r in scale_store.OFFERS.values())]
    )
    extra = [i for i, name in enumerate(scale_store.OFFERS, 1) if not name.startswith("source_")]
    roles = {
        "dense_shared": ("source", [0]),
        "direct_proofs": ("whole", [0]),
        "additional_proofs": ("whole", extra),
    }
    results = {}
    for name, (role, ids) in roles.items():
        view = project(doc, base, role, ids)
        key = shards.put(root, shards.encode(view))
        n = tokens = labels = 0
        for rank in range(3):
            for _, raw, start in shards.read(root, key, role, rank, 3):
                n += 1
                tokens += len(raw) // 2
                if start:
                    labels += len(raw) // 2 - start
        totals = [doc["totals"][i][role] for i in ids]
        require(
            [n, tokens, labels]
            == [sum(t[k] for t in totals) for k in ("records", "positions", "labels")]
        )
        results[name] = dict(manifest=key, records=n, positions=tokens, labels=labels)
    return results


if __name__ == "__main__":
    os.umask(0o077)
    scale_store.verified()
    results = inspect(scale_store.ROOT / scale_store.STAGED)
    require(results == inspect(scale_store.ROOT / scale_store.FRESH))
    print(
        json.dumps(
            dict(root=supply_live.SNAPSHOT, views=results, training=False, release=False),
            indent=2,
        )
    )
