"""Bind the H9 geometry supplement grants and verify every selected original byte span."""

import json
from pathlib import Path
from . import build87 as b, native_sources as src, transport as t
from . import original_offer, source_lm, cache_grants as cg, release_wave as w
from . import screen_subset, evidence_join as ej
from .native_link import geometry_match
from .digest_offer import pin, check, encode, validate

from . import h9_grants as hg
from .link88 import PREFLIGHT, SCOPES as ORIGINAL

SCOPES = ORIGINAL[:3]
BINDINGS = "941a86328b268698580067a5f53665af5099186fcb8fc4fca04753dcec90addc"


def linked(private, guard, settings):
    check(settings in SCOPES)
    i = SCOPES.index(settings)
    label, n, slot, register, packet, grant, producer = settings
    digests = cg.verify(private, guard, settings)
    entry = json.loads(
        (
            Path(__file__).resolve().parents[1] / f"reports/track_e/screening{n}.json"
        ).read_bytes()
    )[label]
    folder, pins = w.packet(private, packet, guard)
    name = f"e-evidence-20261222-{label}-01"
    (c,) = ej.archive(
        folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1
    )
    batch = folder / c["batch"]
    selected = screen_subset.load(
        batch, private / "screening2" / f"additional{slot}.json", entry
    )
    check(pin(encode(digests)) == PREFLIGHT[i])
    raw = (hg.REPORT / "screening_reuse1.json").read_bytes()
    check(pin(raw) == hg.REGISTER)
    reg = json.loads(raw)
    item = reg["offers"][label]
    check(reg["additional_only"] and not reg["admitted"] and not reg["uses"])
    check(
        item["parent"] == entry["comparison"] and item["manifest"] == entry["manifest"]
    )
    path = private / "screening-reuse1" / (label + ".json")
    raw = t.read(path.parent, path.name)
    check(pin(raw) == item["subset"])
    entry.update(
        subset=item["subset"],
        comparison=reg["comparison"],
        retained=len(json.loads(raw)["rows"]),
    )
    prior = selected
    selected = screen_subset.load(batch, path, entry)
    check(selected and prior.keys().isdisjoint(selected))
    raw = (hg.REPORT / "grant_reuse1.json").read_bytes()
    check(pin(raw) == BINDINGS)
    doc = json.loads(raw)
    check(
        doc["register"] == hg.REGISTER
        and doc["producer"] == hg.PRODUCER
        and not doc["uses"]
    )
    digests["manifests"] = doc["manifests"][label]
    grant, producer = hg.PACKETS[label], hg.PRODUCER
    records = {
        x["handle"]: x
        for x in validate(entry["offer"], t.read(batch, "screen.jsonl.gz"))
    }
    root, hashes = w.packet(private, grant, guard)
    name = f"e-original-{label}-20261222-02"
    for kind, use in [("source", "source_lm"), ("original", "proof_supervision")]:
        check(
            hashes[f"e-{kind}-{label}-20261222-02/manifest.json"]
            == digests["manifests"][use]
        )
    parser = json.loads(t.read(root, name + ".parser.json"))
    graph = json.loads(t.read(root, name + ".rights.json"))
    sources = original_offer._grants(
        graph,
        json.loads(t.read(root / name, "manifest.json")),
        c,
        digests["manifests"]["proof_supervision"],
        "proof_supervision",
        "Apache-2.0",
    )
    project = next(iter(c["source_reviews"].values()))["project"]
    origin, rev, _, _ = src.PROJECTS[project]
    check(project == b.GEO)
    local = t.private(private / ("recovery87-" + rev))
    raw = t.read(local, "index.json")
    check(pin(raw) == b.INDEX[project])
    idx = json.loads(raw)
    env = b.rec.inventory(private, guard, i)
    check(env["environment"]["library"] == digests["library"])
    check(env["source_scope"].items() <= idx.items())
    ((review, r),) = c["source_reviews"].items()
    check(
        review == pin(encode(r))
        and r["semantic_module_profile"] == "approved-original-module-v1"
    )
    check(parser["modules"].keys() == r["files"].keys())
    for kind in ("original", "source"):
        role = json.loads(t.read(root, f"e-{kind}-{label}-20261222-02.rights.json"))
        seen = set()
        for node in role["nodes"].values():
            if node["role"] != "source":
                continue
            e = node["evidence"]
            path = e["review"]["module"]
            check(path not in seen and src.allowed(project, path))
            seen.add(path)
            check(
                e["source_review_sha256"] == review
                and e["review"]["review"] == r["files"][path]
            )
            check(r["files"][path]["sha256"] == idx[path])
            check(
                e["original_module"]
                == parser["modules"][path]["semantic_module"]
                == path[:-5].replace("/", ".")
            )
            for field in (
                "semantic_module_profile",
                "replay_receipts",
                "replay_selections",
            ):
                check(e[field] == r[field] and e[field])
        check(seen == parser["modules"].keys())
    rows = []
    views = []
    for q in c["strict"]:
        guard()
        handle = q["evidence"]["handle"]
        record = records.pop(handle)
        if handle not in selected:
            continue
        check(selected.pop(handle) == ej.digest(q["evidence"]))
        file = sources[q["source_id"]]["review"]
        if file["notice"]:
            x, r, f = ej.match(q, record, c)
        else:
            x, r, f = geometry_match(q, record, c, idx)
        check(f == file and f["upstream_path"] == x["path"] and f["attribution"])
        check((r["origin"], r["revision"], r["project"]) == (origin, rev, project))
        check(
            r["license"] == idx["LICENSE"]
            and pin(t.read(local, idx["LICENSE"])) == idx["LICENSE"]
        )
        if "NOTICE" in idx:
            check(
                r["notice_sha256"]
                == idx["NOTICE"]
                == pin(r["original_notice"].encode())
                == pin(t.read(local, idx["NOTICE"]))
            )
        check(idx[x["path"]] == f["sha256"])
        raw = t.read(local, f["sha256"])
        marker = parser["modules"][x["path"]]
        check(pin(raw[: marker["prefix_end"]]) == marker["prefix_sha256"])
        state = ej.reconstruct(q, x, r, f, raw, [])
        views.append(original_offer.render(q, raw, x, r))
        rows.append((q, x, r, f, c, entry, state))
    check(not records and not selected and len(rows) == entry["retained"])
    bindings = {}
    for kind, use in [("original", "proof_supervision"), ("source", "source_lm")]:
        name = f"e-{kind}-{label}-20261222-02"
        payload = (
            views if kind == "original" else [source_lm.project(row) for row in views]
        )
        parts = {k: hashes[f"{name}.{k}.json"] for k in ("rights", "parser", "rows")}
        source_lm.commitments(
            root / (name + ".rows.json"), parts["rows"], payload, len(c["strict"])
        )
        bindings[use] = dict(manifest=digests["manifests"][use], **parts)
    return rows, dict(
        positive=len(rows),
        producer=producer,
        packet=grant,
        grants=bindings,
        subset=entry["subset"],
        source_index=b.INDEX[project],
        uses=[],
        admitted=0,
    )
