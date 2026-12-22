"""Preflight the pinned screening26 pairs. No admission, training or proof credit."""

import json
from pathlib import Path
from . import release_wave as w, original_offer, source_lm, screen_subset, wire
from . import transport as t, cache_grants, composite_intake as composite, breadth
from .digest_offer import check, pin

REGISTER = "278498dc823fe0c7f0abe586ec1fda9ee54f89b2ad1818ca88103c1fa1c57806"
INVENTORY = "7d4ac224b7f3b0791db645c976f24d89ba20df7e9243ed07d15473dfc32fcdf2"
PRODUCER = "71f3abaea3ee4af3de565dc4f0be186bb5f99b45"
GRANTS = {
    "infinitaryyesmeta": (89, "d5a77e94ee318beaca7c2cf5decf99cf22cbcc09db1579b08b9895e215bf27f6"),
    "yesmetavolume": (90, "c0c1c9c16037fca1a7a9a428c41777f9800920323e29bc0d0ff6ac19df23ef82"),
    "axeloverlapspilot": (91, "e89c01fc53a29dbf2611f4c1f9e177012a110688cbdf1a08f087cb57cd84b73a"),
    "axelresearchpilot": (92, "58939ab84b75009913a390edfb7121acfba4b27c7025488ff6ce560c9435e494"),
}
MIT_PROJECTS = {"axeloverlapspilot": "ExactOverlaps", "axelresearchpilot": "MathResearch"}


def scope(private, label):
    slot, grant = GRANTS[label]
    return [label, 26, slot, REGISTER, breadth.packets(private)[label]["packet"], grant, PRODUCER]


def verify(private, guard, label):
    guard()
    spec = scope(private, label)
    if label not in MIT_PROJECTS:
        return cache_grants.verify(private, guard, spec)
    project = MIT_PROJECTS[label]
    origin, rev, _, _ = composite.PROJECTS[project]
    inv = (Path(__file__).resolve().parents[1] / "reports/track_e/composite75.json").read_bytes()
    check(pin(inv) == INVENTORY)
    rec = json.loads(inv)["projects"][project]["report"]
    base = t.private(private / ("original75-" + rev))
    return verify_mit(private, guard, spec, origin, rev, rec, base, "index.json")


def verify_mit(private, guard, spec, origin, rev, rec, base, index):
    check((origin, rev) in {x[:2] for x in composite.PROJECTS.values()})
    return verify_source(private, guard, spec, origin, rev, rec, base, index)


def verify_source(private, guard, spec, origin, rev, rec, base, index):
    from . import expansion

    from . import alpha83
    alpha = (origin, rev) == (alpha83.ORIGIN, alpha83.REV)
    if (origin, rev) == expansion.FOUNDATION or alpha:
        license_id, license_pin = "Apache-2.0", expansion.APACHE
        release = expansion.release_assets.SOURCES["jamesyc/proofs"][3]
        prefix = ""
    else:
        check((origin, rev) in {x[:2] for x in composite.PROJECTS.values()})
        license_id, license_pin = "MIT", composite.MIT
        release, prefix = composite.RELEASE, "formal/"
    raw = t.read(base, index)
    check(pin(raw) == rec["index"])
    idx = json.loads(raw)
    check(idx["LICENSE"] == rec["license"] == license_pin)
    check(pin(t.read(base, license_pin)) == license_pin)
    label, number, slot, register, packet, grant, producer = spec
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
    check(env[0]["release"] == release)
    if alpha:
        # This compiler records a full build plan rather than a library field.
        from . import alpha_definitions84
        from .digest_offer import encode
        native, source, _, _ = alpha_definitions84.verified_sources(private, guard)
        check(source == base and index == "index.json")
        check(env == [native["compiler"], native["environment"]])
        check(len(reviews) == 1 and not env[1]["training_authorization"])
        library = pin(encode(native["library_files"]))
    else:
        library = env[1]["library"]
    check(library == rec["library"])
    for r in reviews:
        check((r["origin"], r["revision"], r["license"]) == (origin, rev, license_pin))
        for path, review in r["files"].items():
            check(review["upstream_path"] == prefix + path)
            h = idx[review["upstream_path"]]
            check(review["sha256"] == h and pin(t.read(base, h, 4 << 20)) == h)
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
        sources = original_offer._grants(graph, manifest, c, h, role, license_id)
        check(set(sources) == set(manifest["source_revisions"]))
        for q in rows.values():
            x = q["row"]
            review = c["source_reviews"][x["parent"]]["files"][x["local_receipt"]["path"]]
            check(sources[q["source_id"]]["review"] == review)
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
        library=library,
        admitted=0,
        uses=[],
        training_authorization=False,
        release=False,
    )
