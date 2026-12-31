"""Check restored v5 against source admissions and frozen independent reviews, without training."""

from collections import Counter, defaultdict
import json
from pathlib import Path

from . import release_v5
from .amended import R, load, read_graph
from .corpus import sha
from .green_verify import reconcile
from .night import OUT, active
from .release import authorize, portable_pack
from .release_v4 import proof_checks
from .v4_audit import pair

MANIFEST = "547522a180d8bc3ce8c2217e46ff30d2684aed85c29fbc6db629e7289999f79e"


def check():
    active()
    root = OUT / "v5b"
    trees = pair(root, OUT / "v5c")
    registry = load(R / "lineage.json")
    item = registry["datasets"]["direct_v5"]
    if (
        item["assessment"] != "GREEN"
        or item["training_authorization"]
        or item["release_approved"]
        or item["manifest"] != MANIFEST
        or sha(root / "manifest.json") != MANIFEST
    ):
        raise ValueError("candidate")
    m = load(root / "manifest.json")
    report = load(root / "receipt.json")
    if (
        report != load(R / "night/candidate5.json")
        or report["code"] != sha(Path(release_v5.__file__))
        or report["audit"] != item["audit"]
        or item["audit"] != release_v5.AMEND
        or m["rights"] != sha(root / "lineage.json")
        or item["rights"] != m["rights"]
        or m["records"] != sha(root / "direct.jsonl")
        or m["fit_ids"] != sha(root / "fit.json")
        or m["tokenizer"] != sha(root / "tokenizer.json")
        or m["tokenizer"] != item["tokenizer"]
        or m["tokenizer_parent"] != item["tokenizer_parent"]
    ):
        raise ValueError("receipt")
    graph = load(root / "lineage.json")
    nodes = graph["lineage"]
    src = nodes[item["source"]]
    d = nodes[item["direct"]]
    old, base = read_graph(3)
    if (
        old["tokenizer"] != graph["tokenizer"]
        or base["fit_ids"] != m["fit_ids"]
        or nodes[graph["tokenizer"]]["sha256"] != m["tokenizer"]
        or src["sha256"] != sha(root / "direct-parents.json")
        or src["grants"] != sha(root / "grants.json")
        or src["attribution"] != sha(root / "direct-notices.json")
        or src["attribution"] != item["notice_register"]
        or d["exclusions"] != sha(root / "excluded.json")
        or d["sha256"] != m["records"]
        or d["parents"] != [item["source"]]
        or graph["direct"] != item["direct"]
    ):
        raise ValueError("ancestry")
    gate, stable, proofs = proof_checks()
    if gate != d["proof_gate"] or gate != item["proof_gate"]:
        raise ValueError("proof gate")
    blocked = 0
    for name, h in m["files"].items():
        key = graph["packs"][name]
        obj = nodes[key]
        use = "pretraining" if name.startswith("dense") else "supervision"
        ancestors = authorize(nodes, key, use)
        if (
            h != sha(root / "packed" / name)
            or h != obj["sha256"]
            or obj["proof_gate"] != gate
            or obj["parents"] != [graph["tokenizer"], graph["direct"]]
        ):
            raise ValueError("pack")
        if use == "supervision":
            portable_pack(nodes, key)
        for ancestor in ancestors:
            try:
                authorize(nodes, key, use, {ancestor})
            except ValueError:
                blocked += 1
            else:
                raise ValueError("revocation")
    for v in (2, 3):
        legacy, _ = read_graph(v)
        try:
            portable_pack(legacy["lineage"], legacy["packs"]["sft.bin"])
        except ValueError:
            blocked += 1
        else:
            raise ValueError("historical SFT")
    rows, parents, notices, rejected, *_ = release_v5.population()
    with (root / "direct.jsonl").open() as f:
        if (
            list(map(json.loads, f)) != list(map(list, rows))
            or parents != load(root / "direct-parents.json")
            or notices != load(root / "direct-notices.json")
            or rejected != load(root / "excluded.json")
        ):
            raise ValueError("reconstruction")
    by_area = defaultdict(Counter)
    for role in ("sft", "dense"):
        for row in (root / "packed" / (role + ".idx")).read_text().splitlines():
            _, kind, u, _, n, *rest = row.split()
            group = parents[u]["path"].split("/")[1]
            by_area[group][kind] += 1
            if role == "dense":
                by_area[group]["content"] += int(n) - 1
            else:
                if proofs[u] != "ok" or u not in stable:
                    raise ValueError("ineligible")
                by_area[group][kind + "_answer"] += int(rest[0]) - 1
    if reconcile(root, root, m) != report["checks"]:
        raise ValueError("census")
    active()
    return dict(
        manifest=MANIFEST,
        trees=trees,
        negative=blocked,
        code=sha(Path(__file__)),
        topics=by_area,
        training_authorization=False,
        release_approved=False,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
