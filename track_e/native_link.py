"""Match the pinned geometry and class-field extensions without changing historical verifier pins."""

import json
from pathlib import Path
from . import native_audit as audit, native_sources as src, native_wave as wave, transport as t
from . import (
    original_offer,
    source_lm,
    cache_grants as cg,
    release_wave as w,
    screen_subset,
    evidence_join as ej,
)
from .project_link import GEOMETRY_NOTICE, GEOMETRY_LICENSE
from .digest_offer import pin, check, encode, validate
from .evidence_join import digest, identity, receipt, AXIOMS


# Mirrors the frozen evidence_join._match checks. A repository-level notice
# exception is specific to the pinned expanded geometry source index below.
def geometry_match(q, rec, c, idx):
    ev = q["evidence"]
    row = q["row"]
    x = row["local_receipt"]
    s = row["syntax"]
    k = row["compiled_keys"]
    r = c["source_reviews"][row["parent"]]
    p = x["path"]
    file = r["files"][p]
    check(
        ev["handle"] == rec["handle"]
        and digest(ev) == rec["binding"]
        and ev["family"] == rec["family"]
    )
    check(ev["role"] == rec["role"] == "proof_supervision" and row["role"] == "strict")
    check(
        ev["member"] == digest(row)
        and ev["source"] == digest(r)
        and ev["rights"]
        == rec["source_review"]
        == digest([r["license"], file, r["permission"], r["teacher"]])
    )
    check(
        ev["software"] == digest(c["software"])
        and ev["parent"] == row["parent"]
        and ev["context"] == x["prefix"]
    )
    check(ev["dependencies"] == digest([x["refs"], x["proof"], x["axioms"]]))
    check(rec["dependencies"] == sorted({digest(n) for n in x["refs"] + x["proof"]}))
    check(
        rec["origins"]
        == [digest([r["origin"], x["revision"], p]), digest([x["revision"], p, x["offsets"]])]
    )
    check(ev["type_key"] == digest(["type", c["staging"], rec["structural"]]))
    check(ev["family"] == digest(["exact-class", c["staging"], rec["structural"]]))
    check(
        ev["features"]
        == digest(
            dict(
                statement=rec["surface"],
                structural=rec["structural"],
                windows=rec["windows"],
                subtrees=rec["subtrees"],
            )
        )
    )
    check(ev["staging"] == c["staging"] and receipt(q) == q["receipt_sha256"])
    check(
        digest(q["type"]) == k["tagged"] == rec["structural"] and k["local"] == x["normalized"]
    )
    check(
        s["key"] == x["key"] == k["key"]
        and p in c["modules"]
        and digest(x["name"]) == rec["name_hash"]
    )
    check(
        x["revision"] == r["revision"]
        and x["environment"] == digest(r["environment"]) == rec["environment"]
    )
    check(all(obj["uses"] == [] for obj in (x, s, row, k, file)))
    check(x["stable"] and x["paired"] and x["compiled"] and set(x["axioms"]) <= AXIOMS)
    check(r["project"] == "DifferentialGeometry" and src.allowed("DifferentialGeometry", p))
    check(file["upstream_path"] == p and file["attribution"] and file["notice"] == "")
    check(
        r["license"] == idx["LICENSE"] == GEOMETRY_LICENSE
        and r["notice_sha256"] == idx["NOTICE"] == GEOMETRY_NOTICE
    )
    check(pin(r["original_notice"].encode()) == GEOMETRY_NOTICE and idx[p] == file["sha256"])
    check(
        file["license"] == "Apache-2.0"
        and file["review"] == "candidate"
        and r["teacher"] is None
    )
    check(
        r["modification"]
        and r["permission"]
        and pin(c["licenses"][r["license"]].encode()) == r["license"]
    )
    sid = identity(
        "source",
        dict(
            origin=r["origin"],
            revision=r["revision"],
            module=p,
            grant=r["license"],
            review=file,
            modification=r["modification"],
            teacher=r["teacher"],
            permission=r["permission"],
        ),
    )
    check(sid == q["source_id"])
    return x, r, file


def original_modules(c, root, parser, idx, label):
    ((review, r),) = c["source_reviews"].items()
    check(
        review == pin(encode(r))
        and r["semantic_module_profile"] == "approved-original-module-v1"
    )
    check(
        r["project"] == "DifferentialGeometry"
        and r["notice_sha256"] == idx["NOTICE"] == pin(r["original_notice"].encode())
    )
    check(set(parser["modules"]) == set(r["files"]))
    for kind in ("source", "original"):
        graph = json.loads(t.read(root, "e-" + kind + "-" + label + "-20261222-01.rights.json"))
        seen = set()
        for node in graph["nodes"].values():
            if node["role"] != "source":
                continue
            e = node["evidence"]
            path = e["review"]["module"]
            check(
                path not in seen
                and path in idx
                and src.allowed("DifferentialGeometry", path)
                and path.endswith(".lean")
            )
            seen.add(path)
            check(
                e["source_review_sha256"] == review
                and e["review"]["review"] == r["files"][path]
            )

            check(
                e["original_module"]
                == parser["modules"][path]["semantic_module"]
                == path[:-5].replace("/", ".")
            )
            keys = (
                ("prior_hold_selections", "recovery_receipts")
                if label == "privaterecovergeometryvolume"
                else ("prior_hold_selection", "recovery_receipt")
            )
            for key in (*keys, "semantic_module_profile"):
                check(e[key] == r[key] and e[key])
        check(seen == parser["modules"].keys())


def linked(private, guard, settings):
    check(settings in wave.SCOPES)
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
    check(project == ("Nyll" if label == "classfieldvolume" else "DifferentialGeometry"))
    local, idx = audit.index(private, guard, project)
    preflight = t.read(private, "role73-preflight.json")
    check(pin(preflight) == wave.GRANTS and json.loads(preflight)[label] == digests)
    if label.startswith("privaterecover"):
        original_modules(c, root, parser, idx, label)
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
        source_index=audit.INDEX[project],
        uses=[],
        admitted=0,
    )
