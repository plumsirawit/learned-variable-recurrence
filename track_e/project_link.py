"""Pinned native source checks for the 4.36 projects. No student outputs."""

import json
import re
from pathlib import Path
from . import project_build as b, project_sources as src, project_inventories as pi
from . import cache_grants as cg, release_wave as w, screen_subset, transport as t
from . import original_offer, source_lm, evidence_join as ej
from .digest_offer import pin, check, encode, validate

GEOMETRY_NOTICE = "2966ba1f8cdec6fb2cf08e2dfbb581320c3588ef70f958ecd416361b4b1e16e3"
GEOMETRY_LICENSE = "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"


def native_geometry(root, r, path, file):
    project = "DifferentialGeometry"
    origin, revision, _ = src.PROJECTS[project]
    check((r["origin"], r["revision"], r["project"]) == (origin, revision, project))
    check(
        re.fullmatch(
            r"DifferentialGeometry/(?:Analysis|Geometry|Topology)/(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+\.lean",
            path,
        )
        and "External/" not in path
    )
    check(file["upstream_path"] == path and file["attribution"] and file["notice"] == "")
    check(r["license"] == GEOMETRY_LICENSE and r["notice_sha256"] == GEOMETRY_NOTICE)
    check(pin(r["original_notice"].encode()) == GEOMETRY_NOTICE)
    idx = t.read(root, "index.json")
    check(pin(idx) == b.INDEX[project])
    index = json.loads(idx)
    check(
        index[path] == file["sha256"]
        and index["LICENSE"] == GEOMETRY_LICENSE
        and index["NOTICE"] == GEOMETRY_NOTICE
    )
    for h in (GEOMETRY_LICENSE, GEOMETRY_NOTICE, file["sha256"]):
        check(pin(t.read(root, h)) == h)


RECOVERED = [
    "privaterecoverclassfieldpartial",
    22,
    80,
    "e7844f64b862d0ffed5b4f16d935aacb476b05b5edb5c55015336245248c308e",
    "d40edb9607e5a7b3a7abdcf695dda3ac1a741afb7a0820092e0ee37941c915db",
    "b1c9a1254812c1e32d42a9352fc0979a6a2fdbf383c1c25763e0ff8a5c152130",
    "dc6c6362b6ee1327ce95b3aea2fd7831b8ce62ce",
]


def original_modules(c, root, parser, idx):
    ((review, r),) = c["source_reviews"].items()
    check(
        review == pin(encode(r))
        and r["semantic_module_profile"] == "approved-original-module-v1"
    )
    check(
        r["project"] == "Nyll"
        and r["root_notice_sha256"] == idx["NOTICE"] == pin(r["root_notice"].encode())
    )
    check(
        r["environment"][1]["library"]
        == "d4396b1180182ce2e2da17566c1e5cd5463b8d1c180f58b5a545c7236d3c8df6"
    )
    check(len(parser["modules"]) == 39)
    for kind in ("source", "original"):
        graph = json.loads(
            t.read(root, "e-" + kind + "-" + RECOVERED[0] + "-20261222-01.rights.json")
        )
        seen = set()
        for node in graph["nodes"].values():
            if node["role"] != "source":
                continue
            e = node["evidence"]
            path = e["review"]["module"]
            check(
                path not in seen
                and path in idx
                and path.startswith("Nyll/")
                and path.endswith(".lean")
            )
            seen.add(path)
            check(
                e["source_review_sha256"] == review
                and e["review"]["review"] == r["files"][path]
            )
            check(r["files"][path]["root_notice_sha256"] == idx["NOTICE"])
            check(
                e["original_module"]
                == parser["modules"][path]["semantic_module"]
                == path[:-5].replace("/", ".")
            )
            for key in ("prior_hold_selection", "recovery_receipt", "semantic_module_profile"):
                check(e[key] == r[key] and e[key])
        check(seen == parser["modules"].keys())


def linked(private, guard, settings):
    check(settings in pi.SCOPES or settings == RECOVERED)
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
    origin, rev, _ = src.PROJECTS[project]
    local = t.private(private / ("upstream-" + rev))
    raw_idx = t.read(local, "index.json")
    check(pin(raw_idx) == b.INDEX[project])
    idx = json.loads(raw_idx)
    if settings == RECOVERED:
        original_modules(c, root, parser, idx)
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
            x, r, f = ej._match(q, record, c, False, geometry_root=local)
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
