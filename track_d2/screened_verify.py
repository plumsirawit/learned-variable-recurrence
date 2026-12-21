"""Verify both screened builds, ancestry and CPU restart cursors without weights."""

from pathlib import Path
from collections import Counter
import json
from . import screened_pack, data_recovery as d, response_balance, value_verify
from .corpus import sha
from .green_verify import reconcile
from .night import OUT, active
from .release import stamp, authorize
from .v4_audit import pair
from .amended import load

CURRENT = "5b3c529765542e9fe1b23a117555cd649316b250338b72970bbc22cd51e7703e"


def confirm(folder):
    trees = pair(folder, OUT / "screened_b")
    m = load(folder / "manifest.json")
    g = load(folder / "lineage.json")
    receipt = load(folder / "receipt.json")
    if (
        sha(folder / "manifest.json") != CURRENT
        or receipt["manifest"] != CURRENT
        or sha(folder / "lineage.json") != m["rights"]
        or m["selection"] != screened_pack.ALLOW
        or sha(OUT / "screening2/allow.json") != m["selection"]
        or sha(folder / "tokenizer.json") != m["tokenizer"]
        or sha(folder / "direct.jsonl") != m["records"]
        or receipt["code"] != sha(Path(screened_pack.__file__))
        or any(x["training_authorization"] or x["release_approved"] for x in (m, g, receipt))
    ):
        raise ValueError("inputs")
    graph = g["lineage"]
    fit = load(folder / "fit.json")
    allowed = dict(load(OUT / "screening2/allow.json"))
    fit_items = {}
    seen = set()
    with (folder / "direct.jsonl").open("rb") as fp:
        for k, u, x, y in map(json.loads, fp):
            role = "formal_lm" if k == "source" else "proof_supervision"
            if allowed.get(stamp(["v6", u])) != role or k not in ("source", "whole", "segment"):
                raise ValueError("positive scope")
            if k == "source":
                fit_items[u] = x
            if k != "segment":
                seen.add(u)
    node = graph[g["fit"]]
    if (
        len(seen) != len(allowed)
        or len(set(fit)) != len(fit)
        or node["parent_ids"] != sha(folder / "fit.json")
        or node["sha256"] != stamp([fit_items[u] for u in fit])
    ):
        raise ValueError("fit")
    authorize(graph, g["tokenizer"], "tokenizer")
    for k, v in m["files"].items():
        key = g["packs"][k]
        if graph[key]["sha256"] != v or sha(folder / "packed" / k) != v:
            raise ValueError("pack")
        if k.startswith("dense"):
            authorize(graph, key, "pretraining")
        else:
            value_verify.require_syntax(graph, key)
    if reconcile(folder, folder, m) != receipt["checks"]:
        raise ValueError("mask")
    return trees, m


def main():
    folder = OUT / "screened_a"
    trees, m = confirm(folder)
    schedule = load(folder / "packed/schedule.json")
    steps = response_balance.per_rank(schedule)
    if Counter(tuple(r) for b in schedule for r in b) != Counter(
        tuple(r) for s in steps for b in s for r in b
    ):
        raise ValueError("coverage")
    n = m["dense_positions"] - 1
    a = [min(d.BLOCK, n - i) for i in range(0, n, d.BLOCK)]
    b = [sum(map(response_balance.labels, s)) for s in steps]
    spec = dict(
        pack=CURRENT,
        rights=m["rights"],
        order=stamp(steps),
        dense=a,
        sft=b,
        world=d.WORLD,
        code=[
            sha(Path(x))
            for x in (__file__, value_verify.__file__, d.__file__, response_balance.__file__)
        ],
    )
    stop = len(a) + len(b)
    cuts = [len(a) - 1, len(a), len(a) + len(b) // 2, stop]
    results = []
    negative = 0
    for sequence in ([stop], cuts):
        hist = [[] for _ in range(d.WORLD)]
        state = d.receipt(spec, 0, hist)
        for end in sequence:
            active()
            value_verify.segment(
                folder,
                spec,
                m["controls"],
                steps,
                json.loads(json.dumps(state)),
                stamp(state),
                hist,
                end,
            )
            state = d.receipt(spec, end, hist)
            if len(sequence) > 1:
                negative += d.negative(state, spec)
        d.compare(spec, hist)
        results.append(stamp(hist))
    if results[0] != results[1]:
        raise ValueError("restart")
    print(
        json.dumps(
            dict(
                manifest=CURRENT,
                trees=trees,
                code=spec["code"],
                history=results[0],
                cuts=cuts[:-1],
                cursor=state["cursor"],
                negative=negative,
                positive_only=True,
                tail=a[-1],
                min_labels=min(b),
                max_labels=max(b),
                weights=False,
                training_authorization=False,
                release_approved=False,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
