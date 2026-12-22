"""Bind native extensions to original grants before local replay."""

import json
from pathlib import Path
from . import native_audit as audit, native_sources as src, transport as t
from . import (
    original_offer,
    source_lm,
    cache_grants as cg,
    release_wave as w,
    screen_subset,
    evidence_join as ej,
)
from . import breadth, legacy_build as legacy, project_owner, geometry_definitions as geo
from .project_link import GEOMETRY_NOTICE, GEOMETRY_LICENSE
from .digest_offer import pin, check, encode, validate
from .evidence_join import digest, identity, receipt, AXIOMS


# Mirrors the frozen evidence_join._match checks. A repository-level notice
# exception is specific to the pinned expanded geometry source index below.
def repository_match(q, rec, c, idx, *, native=None):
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
    project = r["project"]
    if native is not None:
        from . import paired79

        paired79.source(native, r, p, file, idx)
    else:
        check(project in (legacy.COMB, breadth.PROJECT) and src.allowed(project, p))
        notice = (
            GEOMETRY_NOTICE
            if project == breadth.PROJECT
            else "bed85b5e9df506ef7d69bbcb79b94d9d3c743ee3f3093943911a34a6f353f0fe"
        )
        license_id = GEOMETRY_LICENSE if project == breadth.PROJECT else legacy.b.eb.ea.LICENSE
        check(file["upstream_path"] == p and file["attribution"] and not file["notice"])
        check(r["license"] == idx["LICENSE"] == license_id)
        check(r["notice_sha256"] == idx["NOTICE"] == notice)
        check(pin(r["original_notice"].encode()) == notice and idx[p] == file["sha256"])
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


GEOMETRY = [
    "differentialbreadth",
    26,
    88,
    "278498dc823fe0c7f0abe586ec1fda9ee54f89b2ad1818ca88103c1fa1c57806",
    "2dbfd3ab0d165441e60f8ef1cb7e7a214f80baf81029ee0372d6b528ce5078f3",
    "8e5716b2fda154edf31f6d8e43c9d0d22452a769e506f3cade7d50484bf1633d",
    "71f3abaea3ee4af3de565dc4f0be186bb5f99b45",
]
SCOPES = [breadth.SCOPES[0], GEOMETRY]


def linked(private, guard, settings):
    check(settings in SCOPES)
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
    if settings == GEOMETRY:
        check(project == breadth.PROJECT)
        _, local, idx = geo.index(private, guard)
        source_index = geo.INDEX
    else:
        check(project == legacy.COMB)
        local, idx = audit.index(private, guard, project)
        source_index = audit.INDEX[project]
    project_owner.notices(private, project, next(iter(c["source_reviews"].values())))
    check(len(c["source_reviews"]) == 1)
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
            x, r, f = repository_match(q, record, c, idx)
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
        source_index=source_index,
        uses=[],
        admitted=0,
    )
