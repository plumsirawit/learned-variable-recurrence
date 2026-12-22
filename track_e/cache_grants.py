"""Preflight 4.36 or specifically bound InfoGeometry 4.34.1 role graphs. No local proof credit, rendering or publication."""

import json
from pathlib import Path
from . import release_wave as w, original_offer, source_lm, screen_subset, wire
from . import transport as t, economics_assets as ea
from .digest_offer import check, pin

GEOMETRY = (
    "differentialnative",
    20,
    76,
    "f79728ff5f54e46e272b8823affc16c8e7b351630b8222276a7db400366d2930",
    "4ab16c5a8e12c12c49d090f05d18f3a504a7ee4c234429f0aebfbcc61a4f0048",
    "693aaecc5b65d27a527d7ad40434c03c91ddc931ecd127956223e49caf38d5c7",
    "9ec08b536ca052b9ff15fbc2c561622f285e9367",
)


def verify(private, guard, scope):
    label, number, slot, register, packet, grant, producer = scope
    raw = (
        Path(__file__).resolve().parents[1] / "reports/track_e" / f"screening{number}.json"
    ).read_bytes()
    check(pin(raw) == register)
    entry = json.loads(raw)[label]
    folder, pins = w.packet(private, packet, guard)
    evidence = f"e-evidence-20261222-{label}-01"
    (c,) = w.e.ej.archive(
        folder / evidence, pins[evidence + "/manifest.json"], "crosswalk.json.xz", 1
    )
    offer = entry["offer"]
    check(
        c["batch"] == offer["batch_id"]
        and c["projection"] == offer["projection_sha256"]
        and c["staging"] == offer["staging_sha256"]
    )
    selected = screen_subset.load(
        folder / c["batch"], private / "screening2" / f"additional{slot}.json", entry
    )
    rows = {q["evidence"]["handle"]: q for q in c["strict"]}
    check(
        len(rows) == len(c["strict"]) == offer["roles"]["proof_supervision"]
        and len(selected) == entry["retained"]
    )
    for k, v in selected.items():
        check(w.e.ej.digest(rows[k]["evidence"]) == v)
    reviews = list(c["source_reviews"].values())
    env = reviews[0]["environment"]
    if label == "infogeometrypilot":
        from .paired90 import info
        info(private, guard, scope, env)
    else:
        check(env[0]["release"] == ea.ARCHIVE)
    for r in reviews:
        check(r["environment"] == env and r["teacher"] is None and not r["uses"])
        check(offer["source_revisions"] == {r["origin"]: r["revision"]})
    root, hashes = w.packet(private, grant, guard)
    result = {}
    for kind, role, key, render in [
        ("original", "proof_supervision", "proof", "original-declaration-byte-spans-v1"),
        ("source", "source_lm", "source", source_lm.RENDER),
    ]:
        guard()
        name = f"e-{kind}-{label}-20261222-01"
        h = hashes[name + "/manifest.json"]
        manifest = wire.released_manifest(
            t.read(root / name, "manifest.json"),
            dict(kind="pilot", batch_id=name, sha256=h, producer_commit=producer),
            env,
        )
        check(manifest["supersedes"] is None and manifest["render_policy_id"] == render)
        check(
            manifest["split_policy_id"] == "zahedi-screen-2-subset-v1"
            and manifest["exclusion_digest"] == entry["subset"]
        )
        check(
            manifest["source_revisions"]
            == {q["source_id"]: reviews[0]["revision"] for q in c["strict"]}
        )
        check(manifest["counts"][key] == len(rows))
        graph, parser = [
            json.loads(t.read(root, f"{name}.{k}.json")) for k in ("rights", "parser")
        ]
        check(graph["artifact_sha256"] == parser["manifest"] == h and not parser["uses"])
        check(
            parser["screening"] == c["batch"]
            and parser["profile"] == "strict-prefix-outer-declValSimple-v1"
        )
        sources = original_offer._grants(graph, manifest, c, h, role, "Apache-2.0")
        check(set(sources) == set(manifest["source_revisions"]))
        if kind == "original":
            first, proof = sources, parser
        else:
            check(sources == first and parser == dict(proof, manifest=h))
        leaves = source_lm.pinned(root / (name + ".rows.json"), hashes[name + ".rows.json"])
        check(len(leaves) == len(rows) and all(len(leaf) == 4 for leaf in leaves))
        check([leaf[0] for leaf in leaves] == sorted({leaf[0] for leaf in leaves}))
        result[role] = h
    guard()
    return dict(
        transport=grant,
        screen=packet,
        producer=producer,
        register=register,
        subset=entry["subset"],
        manifests=result,
        offered=len(rows),
        selected=len(selected),
        library=env[1]["library"],
        admitted=0,
        uses=[],
        training_authorization=False,
        release=False,
    )
