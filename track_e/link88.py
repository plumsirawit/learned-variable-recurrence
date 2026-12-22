"""Bind screening33 grants and verify every selected original byte span."""

import json
from pathlib import Path
from . import build87 as b, native_sources as src, transport as t
from . import original_offer, source_lm, cache_grants as cg, release_wave as w
from . import screen_subset, evidence_join as ej
from .native_link import geometry_match
from .digest_offer import pin, check, encode, validate

PRODUCER = "de462b3a15ac96deac0cf69695704be29a6b17f2"
REGISTER = "8c5400a5bd5558682e6cf3fbc43ef43bf867750a94663a3288342bc0e37874d9"
GRANTS = [
    "b8cfdd1f497df57d19d15210470239461d90beafc6f62182cd116dba5cd13601",
    "836cf27a5039ef436f99587b628b5b92bc5c884206b2e70d193f345fb6e2fa70",
    "d2e7d6206e3da42008a77e3cf5e9363469fe77cbcd1dfc30fdbad74524dbb40f",
    "45dc1e513ed5c6d343cc3ddeff14012c30cd2c35967ad13643d43bc27cd6b978"
]
PREFLIGHT = [
    "eabbd8d01d5b0ff2aea318a6802cdeb45d9654b2afba1b01d64ccec54ca477c6",
    "0ba5de15d8c59441741e44fea8045b3043390fedbe2b9b9c026a197930ac5986",
    "ac8f7077c846a15d1a94f31c1b68baea45a99d9ca048aceaf2cff0fa671153cc",
    "92be7f5861ee0ceff322fdc3be49cbbea5ffc2356207cd057b42fa581640717c",
]
SCOPES = [
    [label, 33, 103+i, REGISTER, b.rec.delivery(i, False)["packet"], GRANTS[i], PRODUCER]
    for i, label in enumerate(b.rec.LABELS)
]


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
    (c,) = ej.archive(folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    batch = folder / c["batch"]
    selected = screen_subset.load(
        batch, private / "screening2" / f"additional{slot}.json", entry
    )
    records = {
        x["handle"]: x for x in validate(entry["offer"], t.read(batch, "screen.jsonl.gz"))
    }
    root, hashes = w.packet(private, grant, guard)
    name = f"e-original-{label}-20261222-01"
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
    check(project == ("Nyll" if i == 3 else b.GEO))
    local = t.private(private / ("recovery87-" + rev))
    raw = t.read(local, "index.json")
    check(pin(raw) == b.INDEX[project])
    idx = json.loads(raw)
    check(pin(encode(digests)) == PREFLIGHT[i])
    env = b.rec.inventory(private, guard, i)
    check(env["environment"]["library"] == digests["library"])
    check(env["source_scope"].items() <= idx.items())
    ((review, r),) = c["source_reviews"].items()
    check(review == pin(encode(r)) and r["semantic_module_profile"] == "approved-original-module-v1")
    check(parser["modules"].keys() == r["files"].keys())
    for kind in ("original", "source"):
        role = json.loads(t.read(root, f"e-{kind}-{label}-20261222-01.rights.json"))
        seen = set()
        for node in role["nodes"].values():
            if node["role"] != "source":
                continue
            e = node["evidence"]
            path = e["review"]["module"]
            check(path not in seen and src.allowed(project, path))
            seen.add(path)
            check(e["source_review_sha256"] == review and e["review"]["review"] == r["files"][path])
            check(r["files"][path]["sha256"] == idx[path])
            check(e["original_module"] == parser["modules"][path]["semantic_module"]
                  == path[:-5].replace("/", "."))
            for field in ("semantic_module_profile", "replay_receipts", "replay_selections"):
                check(e[field] == r[field] and e[field])
            if project == "Nyll":
                for field in ("dependency_review", "native_import_closure", "recovery_receipt"):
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
        if project == "Nyll":
            # File-specific notices are mandatory. The independent repository notice
            # covers third-party origins, which still need dependency-level review.
            check(
                f["notice"]
                and idx["NOTICE"]
                == pin(t.read(local, idx["NOTICE"]))
                == "639d0387cdd87947a0e49193c5806bd111b47b8e5c1bdfea6619e08f861c1c97"
            )
            if "notice_sha256" in r:
                check(r["notice_sha256"] == idx["NOTICE"])
            if "original_notice" in r:
                check(pin(r["original_notice"].encode()) == idx["NOTICE"])
        elif "NOTICE" in idx:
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
        name = f"e-{kind}-{label}-20261222-01"
        payload = views if kind == "original" else [source_lm.project(row) for row in views]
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
