"""Recover only positively screened Mathlib and Lean rows under detached row commitments."""

import json
import os
from pathlib import Path
import sys

from . import domain_replay as domains, evidence_join as ej, digest_offer, screen_subset, wire
from . import distribution_replay as dist
from .original import profile, pinned, directory, REPLAY
from .original_offer import grants, render
from .source_lm import verify_source, export, commitments
from .digest_offer import check, pin

DRAFT = "ef7c34c9d6d6b3d93bea3a20996f2127480ee39766ed6df11fe7e74cd019190c"


DOMAIN_DRAFT = "7a0a0e7c4ea51df983a0ef3bcd6c926b6e6698c1de8e75ed76f57968838da0c4"


LONG_RESULTS = {
    "extralane5": "a317986c8f5a95e6703d71e1ca25f963e8b61af5b026466ece2d19fb003316c8",
    "distlongpilot": "bef328e7d5b49cf8a8d0063a67c0f6547214a0e7444825d911c2dcf58d5aaee9",
    "distlongb": "5b828888e862d987349f5b990f86c91969535e56df03054469b836e8f2dcf71d",
}


def distribution_profile(label):
    if label in dist.EXTRA_SLOTS:
        return 10, dist.EXTRA_REGISTER, dist.EXTRA_EVIDENCE, "p", 16, dist.EXTRA_SLOTS
    check(label in dist.LONG_SLOTS)
    return 7, dist.LONG_REGISTER, dist.LONG_EVIDENCE, "m", 13, dist.LONG_SLOTS


def long_draft(private, label):
    _, register, evidence, _, _, _ = distribution_profile(label)
    for copy in ("a", "b"):
        folder = private / f"{label}_{copy}"
        check(not any((folder / f).exists() for f in ("STOP", "REVOKED")))
        result = pinned(folder / "result.json", LONG_RESULTS[label])
        check(result["register"] == register and result["evidence"] == evidence)
        check(not result["uses"] and result["admitted"] == 0)
        audit = pinned(folder / "receipt.json", result["replay"])
        check(audit["tool"] == REPLAY and audit["profile"] == label + "-draft")
        check(
            audit["register"] == result["register"]
            and not audit["uses"]
            and not audit["differences"]
        )
        ids = set(pinned(folder / "ids.json", audit["ids"]))
        check(len(ids) == audit["count"] == result["inventory"]["replayed"]["records"])
    return result, ids


def selection(private, accepted, label):
    reports = Path(__file__).resolve().parents[1] / "reports/track_e"
    if label in LONG_RESULTS:
        number, register, evidence, letter, index, slots = distribution_profile(label)
        reg = pinned(reports / f"screening{number}.json", register)[label]
        result, ids = long_draft(private, label)
        archive = ej.archive(
            private / ("evidence_" + letter), evidence, f"crosswalk{index}.json.xz", len(slots)
        )
        (cohort,) = [c for c in archive if c["batch"] == reg["offer"]["batch_id"]]
        slot = slots[label]
        allowed = screen_subset.load(
            accepted / domains.WAVE_ALIASES.get(label, label),
            private / f"screening2/additional{slot}.json",
            reg,
        )
        check(len(allowed) == len(ids) == reg["retained"] and not reg["uses"])
        return result["replay"], ids, reg, cohort, allowed
    if label == "fields":
        draft, jobs, kind = DRAFT, ("draft_a", "draft_b"), "draft"
        slot = 0
    else:
        profiles = [
            (11, domains.HORIZ, domains.HORIZ_EVIDENCE, 37, domains.HORIZ_DRAFT, "horizontal", "horizontal"),
            (12, domains.PAR, domains.PAR_EVIDENCE, 43, domains.PAR_DRAFT, "parallel", "parallel"),
            (9, domains.FRONT, domains.FRONT_EVIDENCE, 34, domains.FRONT_DRAFT, "front", "front"),
            (5, domains.REGISTER, domains.EVIDENCE, 9, DOMAIN_DRAFT, "domains", "domain"),
            (6, domains.WAVES, domains.WAVE_EVIDENCE, 15, domains.WAVE_DRAFT, "waves", "wave"),
            (8, domains.MID, domains.MID_EVIDENCE, 31, domains.MID_DRAFT, "mid", "mid"),
        ]
        matches = []
        for number, registry, files, start, receipt, directory_name, scope in profiles:
            entries = pinned(reports / f"screening{number}.json", registry)
            if label in entries:
                matches.append((entries, registry, files, start, receipt, directory_name, scope))
        check(len(matches) == 1)
        entries, register, evidence, first, draft, name, scope = matches[0]
        check(entries[label]["retained"] > 0)
        copies = "cd" if scope == "parallel" else "ab"
        jobs, kind = tuple(name + "_" + suffix for suffix in copies), scope + "-draft"
        slot = list(entries).index(label) + first
    for job in jobs:
        check(not any((private / job / flag).exists() for flag in ("STOP", "REVOKED")))
        audit = pinned(private / job / "receipt.json", draft)
        check(audit["tool"] == REPLAY and audit["profile"] == kind and not audit["uses"])
        ids = set(pinned(private / job / "ids.json", audit["ids"]))
        check(len(ids) == audit["count"])
    if label == "fields":
        reg = pinned(reports / "screening2.json", audit["register"])[label]
        archive = ej.archive(private / "evidence_a", ej.MANIFEST, "crosswalk.json.xz", 3)
        (cohort,) = [c for c in archive if c["batch"] == reg["offer"]["batch_id"]]
    else:
        check(audit["frontier"] == ej.FRONTIER and audit["register"] == register)
        reg = entries[label]
        cohort = domains.sources(private, entries, evidence)[reg["offer"]["batch_id"]]
    allowed = screen_subset.load(
        accepted / domains.WAVE_ALIASES.get(label, label),
        private / f"screening2/additional{slot}.json",
        reg,
    )
    check(len(allowed) == reg["retained"] and not reg["uses"])
    return draft, ids, reg, cohort, allowed


def run(base, private, accepted, frontier, out, vocab, label="fields"):
    check(out in ("a", "b", "c", "d"))
    draft, ids, reg, c, allowed = selection(private, accepted, label)
    records = {
        r["handle"]: r
        for r in digest_offer.validate(
            reg["offer"],
            (accepted / domains.WAVE_ALIASES.get(label, label) / "screen.jsonl.gz").read_bytes(),
        )
    }
    pins = profile(label)
    folder = directory(private, label)
    m = pinned(folder / "manifest.json", pins["offer"])
    wire.manifest((folder / "manifest.json").read_bytes(), dict(m, sha256=pins["offer"]))
    check(
        m["exclusion_digest"] == reg["subset"]
        and m["batch_id"] == f"e-original-{label}-20261221-01"
    )
    g = pinned(folder / (m["batch_id"] + ".rights.json"), pins["rights"])
    parser = pinned(folder / (m["batch_id"] + ".parser.json"), pins["parser"])
    check(g["artifact_sha256"] == parser["manifest"] == pins["offer"])
    check(parser["screening"] == reg["offer"]["batch_id"])
    check(parser["uses"] == [] and parser["profile"] == "strict-prefix-outer-declValSimple-v1")
    check(
        c["batch"] == parser["screening"]
        and c["projection"] == reg["offer"]["projection_sha256"]
        and c["staging"] == reg["offer"]["staging_sha256"]
    )
    count = reg["offer"]["roles"]["proof_supervision"]
    check(count == len(c["strict"]) and m["counts"]["proof"] == count)
    sources = grants(g, m, c, pins["offer"])
    if label in LONG_RESULTS:
        root = base / "lean-4.37.0-rc2-linux"
        trusted = set()
        origin, revision = "leanprover/lean4", "97c12b4b3a30da846df0acb6ea9bedffa21428ea"
    else:
        root = base / "ready/runtime"
        trusted = {v[0] for v in pinned(frontier, ej.FRONTIER)["inputs"]}
        origin, revision = (
            "leanprover-community/mathlib4",
            "0c200c9b54fe785fbaeea52be8f47c60245788bc",
        )
    rows = []
    for q in c["strict"]:
        u = q["evidence"]["handle"]
        x, r, f = ej.match(q, records.pop(u), c)
        check(sources[q["source_id"]]["review"] == f)
        if u not in allowed:
            continue
        check(q["example_id"] in ids and r["origin"] == origin)
        check(r["revision"] == revision and r["license"] == pin((root / "LICENSE").read_bytes()))
        path = ej.source_path(x["path"], r["origin"], {r["origin"]: root}, trusted)
        check(path is not None)
        raw = ej.read_source(path)
        ev = parser["modules"][x["path"]]
        check(pin(raw[: ev["prefix_end"]]) == ev["prefix_sha256"])
        ej.reconstruct(q, x, r, f, raw, [])
        rows.append(render(q, raw, x, r))
    check(not records and len(rows) == len(allowed) == reg["retained"])
    commitments(folder / (m["batch_id"] + ".rows.json"), pins["rows"], rows, count)
    sp = json.loads(Path(__file__).with_name("source_pins.json").read_bytes())[label]
    sm, projected = verify_source(private, label, rows, c, m, g, reg, sp)
    for source, items, meta, prefix, info in [
        (False, rows, m, "admit_", pins),
        (True, projected, sm, "dense_", sp),
    ]:
        target = private / (prefix + label + "_" + out)
        export(
            label,
            target,
            vocab,
            items,
            dict(allowed),
            reg,
            meta,
            dict(info, replay=draft),
            rows,
            source,
        )


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:5]), sys.argv[5], Path(sys.argv[6]), *sys.argv[7:])
