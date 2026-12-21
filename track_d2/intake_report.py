"""Reconcile public E receipts beyond a frozen pack. Never opens or updates a corpus."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from .shards import encode, require
from .supply_live import load, pending_math, sha

ROOT = Path(__file__).resolve().parents[1] / "reports/track_d2"
CONSUMER = "8749e4ed09d2455432e3b4ed704739538905ad919411c4064338932d2ada5e69"
GRAPH = "4a48662696312161158e151e8b1527c32293775c7fee163f39a5f41101c3c1d3"


def paired(graph, reg, vocab):
    review = graph["screening6"]
    totals = pending_math(reg, review, vocab)
    pins = {}
    for label, entry in reg.items():
        if not entry["retained"]:
            require(all(k + label not in graph for k in ("proof_", "source_")))
            continue
        proof = graph["proof_" + label]["decision"]
        counts = review["draft"]["inventory"][label]["verified"]
        dense = dict(counts, input=counts["input"] + counts["answer"], answer=0)
        for role, key, size in [
            ("proof_supervision", "proof_" + label, counts),
            ("source_lm", "source_" + label, dense),
        ]:
            node = graph[key]
            d = node["decision"]
            require(
                node["status"] == "candidate" and node["manifest"] not in graph.get("revoked", [])
            )
            require(node["manifest"] == sha256(encode(d) + b"\n").hexdigest())
            require(d["review"] == "GREEN" and d["uses"] == [role] and d["teacher"] is None)
            require(not d["release"] and not d["training"] and d["vocab_measurement"] == vocab)
            require(d["producer"] == "2be35105454da4ff73642cd6f6971014732c4237")
            require(d["subset"] == entry["subset"] and d["proof_parent"] == proof["offer"])
            require(d["replay"] == review["draft"]["replay"])
            require(d["admitted"] == d["verified"] == d["retained"] == entry["retained"])
            require(d["inventory"] == {"admitted": size})
            pins[key] = dict(
                manifest=node["manifest"], commitment=sha256(encode(node)).hexdigest()
            )
    return totals, pins


def drafts(review, reg):
    require(not review["uses"] and not review["training_authorization"] and not review["release"])
    require(review["admitted"] == 0 and review["draft"].keys() == reg.keys())
    counts, outcomes = Counter(), Counter()
    for name, entry in reg.items():
        draft = review["draft"][name]
        require(draft["register"] == review["sha256"] and draft["evidence"] == review["evidence"])
        require(not entry["uses"] and not draft["uses"] and draft["admitted"] == 0)
        require(sum(entry["outcomes"].values()) == entry["offer"]["roles"]["proof_supervision"])
        require(set(draft["inventory"]) == {"replayed"})
        inv = draft["inventory"]["replayed"]
        require(inv["records"] == entry["retained"] <= entry["outcomes"]["screen_negative"])
        require(all(type(inv[k]) is int and inv[k] > 0 for k in ("input", "answer")))
        counts.update(inv)
        outcomes.update(entry["outcomes"])
    return counts, outcomes


def report(reports):
    graph = reports / "lineage.json"
    require(sha(graph) == GRAPH)
    g = load(graph)
    base = load(ROOT / "supply.json")
    frozen = load(ROOT / "lineage.json")["incremental_candidate"]
    require(
        sha(ROOT / "supply.json") == frozen["census"] and base["snapshot"] == frozen["snapshot"]
    )
    old, new = (reports / f"screening{i}.json" for i in (6, 7))
    screen = base["screened"]
    require(sha(old) == g["screening6"]["sha256"] == screen["wave_register"])
    require(sha(new) == g["screening7"]["sha256"])
    ready, pins = paired(g, load(old), base["tokenizer"])
    require(
        screen["draft_only"] == ready
        and {x["manifest"] for x in pins.values()}.isdisjoint(
            x["manifest"] for x in frozen["evidence"].values()
        )
    )
    draft, outcomes = drafts(g["screening7"], load(new))
    require(load(old).keys().isdisjoint(load(new)))
    return dict(
        consumer=CONSUMER,
        lineage=GRAPH,
        snapshot=frozen["snapshot"],
        census=frozen["census"],
        grants=pins,
        pending_pack=ready,
        pending_grants=draft,
        register=sha(new),
        cohorts=screen["cohorts"] + len(load(new)),
        outcomes=Counter(screen["outcomes"]) + outcomes,
        retained=screen["retained"] + draft["records"],
        added_to_pack=0,
        uses=[],
        training=False,
        release=False,
        scoring=False,
    )


if __name__ == "__main__":
    import sys

    print(json.dumps(report(Path(sys.argv[1])), indent=2, sort_keys=True))
