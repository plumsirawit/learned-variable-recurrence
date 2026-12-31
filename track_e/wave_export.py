"""Reconcile the agreed positive overlap of two isolated verification passes."""

import json
from . import released_export as base, release_wave as wave, released as e, transport as t
from .digest_offer import pin, encode, check

GRANTS = "d5c5507a0be6744f43d55eba19d0553dc50a6ab7cc2c4073285b217d0c2857eb"
LIB = "87c3e55dd52df91e01f7f53806511134e6f86384e134b37417aaaee7ff9a56e1"
CHECKS = [
    (
        "632206908c605a0cfc21548d00a499094c7e72a7b10306439ef061b3451a2da0",
        "f86462fe05b0d566a70419a4487254393a476143e4ea8506794ffe4cd522e429",
    ),
    (
        "3faa58dbb983e21400a6a8c16706a1586ec800d567b7f64d62a3b3302deeb96d",
        "a0a79557e5608644d1af8e03e495b10abb2075acb13136b68615837a160c2bbf",
    ),
]


def verified(private, *, checks=CHECKS, library=LIB, grants=GRANTS, expected=1498, counts=None):
    runs = []
    for checker, digest in checks:
        root = private / ("checks-" + pin(encode([library, grants, checker])))
        raw = t.read(root, digest + ".json")
        check(pin(raw) == digest)
        doc = json.loads(raw)
        check(
            doc.pop("checker") == checker and doc["library"] == library and doc["grants"] == grants
        )
        check(
            doc["counts"] == ({"ok": 206} if counts is None else counts)
            and len(set(doc["examples"])) == doc["verified"] == expected
        )
        runs.append(doc)
    check(runs[0] == runs[1])
    return set(runs[0]["examples"])


def export(private, vocab, suffix, guard, formal):
    check(suffix in ("c", "d"))
    return materialize(private, vocab, suffix, guard, formal, wave, verified(private), GRANTS, CHECKS)


def materialize(private, vocab, suffix, guard, formal, batch, remaining, grants, checks, *, license_id="MIT"):
    check(suffix in ("c", "d"))
    pairs = {}
    outputs = {}
    for label, settings in batch.COHORTS.items():
        guard()
        rows, pair = batch.linked(private, guard, label, settings)
        pairs["bhptscalebhpt" if label == "bhptrecovery" else label] = pair
        visible = []
        passed = set()
        holds = {}
        for q, x, r, f, _, _ in rows:
            if license_id == "Apache-2.0":
                from . import economics_verify
                check(batch is economics_verify and f["license"] == license_id)
                raw = t.read(private / "econ_sources", f["sha256"], 4 << 20)
            else:
                check(license_id == "MIT" and f["license"] == license_id)
                raw = t.read(private / "released_dependencies", f["sha256"], 4 << 20)
            lexical = e.ej.reconstruct(q, x, r, f, raw, []) == "lexical_pass"
            ex, a, receipt = base.original_offer.render(q, raw, x, r)
            uid = q["example_id"]
            check(uid == ex["example_id"])
            visible.append((ex, dict(a, rights=license_id), receipt))
            if uid in remaining:
                check(lexical)
                remaining.remove(uid)
                prompt, body = ex["input_lean"], ex["target_lean"]
                if all(
                    formal(text) and base.original_offer.clean_checked_original(text, label)
                    for text in (prompt, body, prompt + body)
                ):
                    passed.add(uid)
                else:
                    holds[uid] = "formal_hold"
            elif lexical:
                if batch is wave:
                    check(r["project"] == "BHPT")
                    holds[uid] = "dependency_hold"
                else:
                    holds[uid] = "replay_hold"
            else:
                holds[uid] = "lexical_hold"
        # Freeze one representative per visible declaration across both roles.
        seen = set()
        for example, audit, _ in sorted(visible, key=lambda r: r[0]["example_id"]):
            uid = example["example_id"]
            if uid in passed:
                digest = audit["original_sha256"]
                if digest in seen:
                    passed.remove(uid)
                    holds[uid] = "duplicate_text"
                seen.add(digest)
        outputs[label] = (label, pair, visible, passed, holds)
    check(not remaining and pin(encode(pairs)) == grants)
    pins = {}
    for label, pair, rows, passed, holds in outputs.values():
        guard()
        for source in (False, True):
            key = ("source_" if source else "") + label
            pins[key] = base.write(
                private,
                vocab,
                label,
                suffix,
                pair,
                rows,
                passed,
                source,
                replays=checks,
                holds=holds,
                license_id=license_id,
            )
    guard()
    print(pin(encode(pins)), sum(len(x[3]) for x in outputs.values()), flush=True)
