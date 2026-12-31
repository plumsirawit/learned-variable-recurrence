"""MathResearch screening28 only. Keep unavailable modules outside both roles."""

from collections import Counter, defaultdict
import json

from . import axel_review as audit, axel_replay as replay, paired79, transport as t
from .digest_offer import check, encode, pin

PROJECT = "MathResearch"
BUILD = "560fabbcf5a908d8a319568e0c9eaf9358334487a347156b6769f6c6ac3c3038"
TREE = "cba3f4222599076e421dc098169549b248068386611a32b175b4bac8ffdafce8"
DOCS = {
    "README.md": "7c0adf0756b16fb69b3f57e472d76e921922d2c8280abb721df388669d654000",
    "formal/README.md": "a04b8e5e7880a58d92b739c1ed5e4f5df4910572b91639c0decca6949a23991f",
}
GROUPS = [row for row in paired79.BATCHES if row[1] == PROJECT]
LANES = {
    "a": "a5d3ea278d00ea68146d1dac03efd432c9a5ff1e70f0f2e3d6c4ff8a06ca9137",
    "b": "f1c8628e01b736c1dd824a184918f080f8fee981337cfcf0265901b645e456c9",
    "owner": "1e82bdbe9bb93cc4793025cd5312a7a63508d187694bceb3b8f851b6525ff8da",
}


def selection(private, guard, built):
    tasks = defaultdict(set)
    excluded = {}
    grants = {}
    seen = set()
    for row in GROUPS:
        rows, receipt = paired79.selected(private, guard, row)
        grants[row[0]] = pin(encode(receipt))
        for q, x, _, _, _, _, state in rows:
            uid = q["example_id"]
            check(uid not in seen)
            seen.add(uid)
            if state == "lexical_pass":
                if x["path"] in built:
                    tasks[x["path"]].add(uid)
                else:
                    excluded[uid] = "build_hold"
    check(len(seen) == 497 and len(excluded) == 46)
    check(len(tasks) == 269 and sum(map(len, tasks.values())) == 448)
    return tasks, excluded, grants


def agreement(expected, first, second, owner):
    # A missing receipt or partial file cannot imply that all its proofs passed.
    for entry in (first, second, owner):
        check(entry["status"] in ("ok", "partial"))
        check(len(entry["ok"]) == len(set(entry["ok"])))
        check(set(entry["ok"]) <= expected)
        check((entry["status"] == "ok") == (set(entry["ok"]) == expected))
    check(first == dict(second, engine=first["engine"]))
    return set(first["ok"]).intersection(owner["ok"])


def readback(private, guard):
    check(list(LANES) == ["a", "b", "owner"] and len(set(LANES.values())) == 3)
    _, built, sources, deps = replay.library(private, guard, PROJECT, BUILD)
    tasks, excluded, grants = selection(private, guard, built)
    claims = {}
    engines = set()
    for lane, digest in LANES.items():
        raw = t.read(private, f"dual80-{PROJECT}-{lane}.json")
        check(pin(raw) == digest)
        doc = json.loads(raw)
        check(doc["lane"] == lane and doc["build"] == BUILD and doc["project"] == PROJECT)
        check(doc["finished"] and doc["selected"] == 497 and doc["submitted"] == 448)
        check(doc["grants"] == grants and not doc["admitted"] and not doc["uses"])
        check(doc["engine"] not in engines)
        engines.add(doc["engine"])
        root = t.private(private / ("axel-check-" + doc["engine"]))
        check(t.read(root, "summary-" + digest + ".json") == raw)
        data = t.read(root, "outcome-" + doc["receipt"] + ".json")
        check(pin(data) == doc["receipt"])
        items = json.loads(data)
        check(items.keys() == tasks.keys() and len(items) == doc["files"])
        check(Counter(r["status"] for r in items.values()) == doc["outcomes"])
        check(sum(len(r["ok"]) for r in items.values()) == doc["passed"])
        for path, item in items.items():
            guard()
            check(item["engine"] == doc["engine"] and item["source"] == sources[path][1])
            check(pin(t.read(root, item["output"])) == item["output"])
            if lane == "owner":
                check(set(item["native"]) == replay.closure(path, deps))
        claims[lane] = items
    verified = {}
    imports = set()
    for path, expected in tasks.items():
        passed = agreement(expected, *(claims[k][path] for k in LANES))
        imports.update(claims["owner"][path]["native"])
        verified.update(dict.fromkeys(passed, path))
        excluded.update(dict.fromkeys(expected - passed, "replay_hold"))
    check(len(imports) == 534 and len(verified) + len(excluded) == 494)
    return sources, imports, verified, grants, excluded


def review(private, guard, formal, suffix=None, vocab=None):
    sources, imports, verified, grants, excluded = readback(private, guard)
    root, notices, rights = audit._rights(private, guard, sources, imports, PROJECT, TREE, DOCS)
    return audit._decide(private, guard, formal, suffix, vocab, verified, grants, imports, root,
                         notices, rights, GROUPS, PROJECT, BUILD, LANES, excluded, "80")
