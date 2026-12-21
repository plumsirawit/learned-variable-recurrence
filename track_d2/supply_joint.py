"""Read-only accounting across disjoint v5 inventories, without a training stream."""

from collections import Counter
import json
from pathlib import Path

from . import pack_extension5 as ext, verify_v5
from .amended import load, R
from .corpus import sha
from .f2_overlap import coverage
from .green_verify import reconcile
from .night import active, OUT
from .release import authorize, portable_pack
from .v4_audit import pair

EXTRA = "d86ab03d6881f5862d66b4723d8373469cbf002ea4f8dd038df3bed7b943b8e1"


def extension(p):
    trees = pair(p, OUT / "extra_pack_b")
    item = load(R / "lineage.json")["datasets"]["extension_v5"]
    m = load(p / "manifest.json")
    g = load(p / "lineage.json")
    r = load(p / "receipt.json")
    nodes = g["lineage"]
    src = nodes[item["source"]]
    d = nodes[item["direct"]]
    if (
        sha(p / "manifest.json") != EXTRA
        or item["manifest"] != EXTRA
        or item["assessment"] != "GREEN"
        or m["parent"] != verify_v5.MANIFEST
        or g["direct"] != item["direct"]
        or d["parents"] != [item["source"]]
        or any(x["training_authorization"] or x["release_approved"] for x in (m, g, r, item))
        or r["code"] != sha(Path(ext.__file__))
        or any(x[k] != m[k] for x in (r, item) for k in ("rights", "parent", "tokenizer"))
        or r["manifest"] != EXTRA
        or m["rights"] != sha(p / "lineage.json")
        or src["attribution"] != sha(p / "notices.json")
        or src["attribution"] != item["notice_register"]
        or src["grants"] != sha(p / "grants.json")
        or src["sha256"] != sha(p / "parents.json")
        or m["tokenizer"] != sha(p / "tokenizer.json")
        or any(
            h != ext.PROFILE
            for h in (item["proof_gate"], d["proof_gate"], src["review"], r["profile"])
        )
        or d["excluded"] != sha(p / "excluded.json")
        or any(h != m["records"] for h in (d["sha256"], sha(p / "direct.jsonl"), item["records"]))
    ):
        raise ValueError("supplement binding")
    parents, notes, rows, excluded, base, old = ext.evaluate()
    if (
        parents != load(p / "parents.json")
        or notes != load(p / "notices.json")
        or excluded
        or load(p / "excluded.json")
        or m["tokenizer"] != old["tokenizer"]
        or g["tokenizer"] != base["tokenizer"]
        or old["controls"] != m["controls"]
    ):
        raise ValueError("population")
    with (p / "direct.jsonl").open() as f:
        if list(map(json.loads, f)) != list(map(list, rows)):
            raise ValueError("projection")
    blocked = 0
    for name, h in m["files"].items():
        root = g["packs"][name]
        obj = nodes[root]
        use = "pretraining" if name.startswith("dense") else "supervision"
        if (
            obj["sha256"] != h
            or sha(p / "packed" / name) != h
            or obj["role"] != name
            or obj["proof_gate"] != ext.PROFILE
            or obj["parents"] != [g["tokenizer"], g["direct"]]
        ):
            raise ValueError("file")
        if use == "supervision":
            portable_pack(nodes, root)
        for key in authorize(nodes, root, use):
            try:
                authorize(nodes, root, use, {key})
            except ValueError:
                blocked += 1
            else:
                raise ValueError("revocation")
    if reconcile(p, p, m)["verified"] != r["verified"]:
        raise ValueError("replay")
    return trees, blocked


def census():
    active()
    base, extra = OUT / "v5b", OUT / "extra_pack_a"
    verified = verify_v5.check()
    trees, blocked = extension(extra)
    totals = Counter()
    seen, answers = set(), set()
    for p in (base, extra):
        active()
        data = (p / "packed/dense.bin").read_bytes()
        for line in (p / "packed/dense.idx").read_text().splitlines():
            _, k, _, off, n = line.split()
            start = int(off)
            raw = data[2 * start : 2 * (start + int(n) - 1)]
            totals[k] += 1
            totals["content"] += len(raw) // 2
            totals["recurring"] += coverage(raw, seen)
        data = (p / "packed/sft.bin").read_bytes()
        for line in (p / "packed/sft.idx").read_text().splitlines():
            _, k, _, off, n, loss = line.split()
            end = int(off) + int(n)
            answer = data[2 * (end - int(loss) + 1) : 2 * end]
            totals[k] += 1
            totals[k + "_answer"] += len(answer) // 2
            totals["labels"] += int(loss)
            if k == "whole":
                answers.add(answer)
        if p == base:
            prior = totals["recurring"]
            previous = len(answers)
    totals["theorem_types"] = totals["whole"] + totals["source"]
    totals["parents"] = totals["theorem_types"] + totals["definition"]
    totals["distinct_whole_answers"] = len(answers)
    totals["new_distinct_whole_answers"] = len(answers) - previous
    totals["extra_recurring_with_base"] = totals["recurring"] - prior
    totals["positions"] = totals["source"] + totals["definition"] + totals["content"]
    steps, tail = divmod(totals["positions"] - 1, 98304)
    active()
    return dict(
        base=verify_v5.MANIFEST,
        extension=EXTRA,
        base_tree=verified["trees"],
        extension_tree=trees,
        extension_revocations=blocked,
        inventory=totals,
        hypothetical_full_steps=steps,
        hypothetical_tail=tail,
        code=sha(Path(__file__)),
        track_e_included=False,
        merged=False,
        training_authorization=False,
        release_approved=False,
    )


if __name__ == "__main__":
    print(json.dumps(census(), indent=2))
