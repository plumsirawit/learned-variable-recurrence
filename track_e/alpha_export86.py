"""Authenticate the two compiler checks and both transitive traversals before export."""

import json
from pathlib import Path
from . import alpha_verify86 as v, axel_review, released_export, original_offer, transport as t
from .admission import screened
from .digest_offer import check, pin, encode

CHECKS = {
    "source": "ccd655a4d9412cb0678e417dbadc196a6b20970ada1aa50572204f03c2d20776",
    "owner": "49350676bd51d657929ec6665b2ad3a7677bef88e9c4fefcfebe50d46fff790a",
    "a": "b5dfa3d1e0136cc7686323b28cbbcdcca6423bc48516300dd2608854266de244",
    "b": "1a313d95a6db8709bbc7d5b308b48c430f97b831f782182eb3d7937de2831a6b",
}
PROOFS = "8c7c0f067d7650710241ba264514a7387a1e84f09f07cfdf77925f81648b8336"
DOCS = {
    "AGENTS.md": "ccab1f53bb4d50a5cdebfb0ca51b51f978bad66e143eef8ba501c55d0dc5ddf4",
    "README.md": "82f78c393a2d7777bea29ace5166c58ca1ca05841dc4bc99b97ec760396738b7",
    "references.yml": "528e2c96828d2de8d5c4e5ee3c0c25c47efc190ec9f44a2dbcc6a752f0c6afd9",
}


def read(private, digest):
    raw = t.read(private, "alpha86-" + digest)
    check(pin(raw) == digest)
    return raw


def clean_trace(data, order):
    rows = data.splitlines()
    check(rows.pop() == b"COMPLETE")
    parsed = [json.loads(row) for row in rows]
    check(parsed[:2] == [[1, True, False], [3, True, False]])
    check(len(order) == len(set(order)) == 18 and len(parsed) == 20)
    for count, hit, unknown in parsed[2:]:
        check(type(count) is int and count > 0 and hit is False and unknown is False)
    return dict(zip(order, parsed[2:], strict=True))


def check_evidence(private, guard, formal):
    groups, grant, _, origin, idx, built, parent = v.inputs(private, guard)
    check(DOCS.items() <= idx.items())
    for path in built:
        check(axel_review.covered(t.read(origin, idx[path])))
    record = v.review.read(v.f.a.f.e.REPORTS, "alpha85.json", PROOFS)
    proof = v.review.audit(private, guard, formal)
    check(proof == record["readback"] and proof["formal_pass"] == 16)
    _, _, _, notices = v.f.verified_sources(private, guard)
    check(pin(encode(notices)) == record["notices"])
    checks, traces = {}, []
    for lane, h in CHECKS.items():
        guard()
        doc = json.loads(read(private, h))
        check(doc["lane"] == lane and doc["code"] == pin(Path(v.__file__).read_bytes()))
        check(doc["grant"] == pin(encode(grant)) and doc["build"] == v.run.BUILD)
        check(doc["parent"] == v.run.build.n.BUILD and not doc["uses"] and not doc["admitted"])
        if lane in ("source", "owner"):
            check(doc["engine"] == v.d.ENGINE)
            for (request, output), (path, group) in zip(doc["outputs"], sorted(groups.items()), strict=True):
                check(request == pin(v.definition_request(lane, group, t.read(origin, idx[path]))))
                data = read(private, output)
                check(v.d.compare(data, lane, group) == sorted(r["id"] for r in group.values()))
                if lane == "owner":
                    (imports,) = [json.loads(x[8:]) for x in data.splitlines() if x.startswith(b"IMPORTS ")]
                    check("Batteries.Tactic.OpenPrivate" not in imports)
                    for name in imports:
                        if name.startswith("AlphaCentauri."):
                            check(name.replace(".", "/") + ".lean" in built)
                        if name.startswith("Foundation."):
                            check((parent / (name.replace(".", "/") + ".olean")).is_file())
        else:
            check(doc["engine"] == v.HARNESS)
            order, _, raw = v.topology(private, guard, groups, built, parent, lane)
            ((request, output),) = doc["outputs"]
            check(request == pin(raw))
            traces.append(clean_trace(read(private, output), order))
        checks[lane] = doc
    check(traces[0] == traces[1])
    return groups, origin, grant, proof, dict(
        checks=checks, lanes=CHECKS, proof_inventory=PROOFS, docs=DOCS, notices=record["notices"],
        source_index=pin(encode(idx)), closure=pin(encode(traces[0])), roots=18,
        minimum=min(x[0] for x in traces[0].values()), maximum=max(x[0] for x in traces[0].values()),
        teacher=None, training=False, release=False, uses=[])


def export(private, guard, formal, vocab, suffix):
    from tokenizers import Tokenizer

    check(suffix in ("c", "d"))
    check(pin(vocab.read_bytes()) == "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66")
    groups, origin, grant, proof, audit = check_evidence(private, guard, formal)
    evidence = t.put(private, "alpha86-" + pin(encode(audit)), encode(audit))
    label = v.run.grants.SPEC[0]
    rows, pair_grant = v.run.grants.selected(private, guard)
    check(pair_grant == proof["grant"])
    pair = dict(packet=pair_grant["transport"], producer=pair_grant["producer"],
                subset=pair_grant["subset"], grants={})
    _, hashes = v.w.packet(private, pair["packet"], guard)
    for kind, role in (("original", "proof_supervision"), ("source", "source_lm")):
        name = f"e-{kind}-{label}-20261222-01"
        pair["grants"][role] = dict(manifest=pair_grant["manifests"][role],
            **{k: hashes[name + "." + k + ".json"] for k in ("parser", "rights", "rows")})
    def decision(key):
        h = proof[key]
        return v.review.read(private, "alpha85-" + h + ".json", h)
    passed, holds = set(decision("positive")), decision("excluded")
    check(len(passed) == 16 and passed.isdisjoint(holds))
    check(passed | holds.keys() == {q["example_id"] for q, *_ in rows})
    visible = []
    for q, x, src, file, *_ in rows:
        guard()
        raw = t.read(origin, file["sha256"])
        check(pin(raw) == file["sha256"] and file["license"] == "Apache-2.0")
        ex, claim, receipt = original_offer.render(q, raw, x, src)
        visible.append((ex, dict(claim, rights=file["license"]), receipt))
    roles = {}
    for source in (False, True):
        guard()
        roles[("source_" if source else "proof_") + label] = released_export.write(
            private, vocab, label, suffix, pair, visible, passed, source, holds=holds,
            license_id="Apache-2.0", replays=list(enumerate([*v.review.LANES.values(), evidence])))
    tok = Tokenizer.from_file(str(vocab))
    folder = t.directory(private, "dense_alphacentauridefinitions_" + suffix)
    sources, ancestry, decisions = [], [], {}
    content = 0
    for path, group in sorted(groups.items()):
        for name, item in sorted(group.items()):
            guard()
            text = item["text"]
            check(formal(text) and screened(text) and ":=" in text)
            ids = tok.encode(text).ids
            check(ids and tok.decode(ids) == text and len(ids) <= 4096)
            content += len(ids)
            digest = pin(text.encode())
            decisions[item["id"]] = "admitted"
            sources.append(["source", digest, text, ""])
            ancestry.append([digest, item["id"], item["source"], item["receipt"]])
    check(len(decisions) == len({x[1] for x in sources}) == 2)
    files = {name: t.put(folder, name, b"".join(encode(x) + b"\n" for x in records))
             for name, records in [("direct.jsonl", sources), ("ancestry.jsonl", ancestry)]}
    original, supplement = v.f.offer()
    definition = dict(
        batch=v.f.BATCH.replace("e-screen-", "e-source-"), producer=grant["producer"],
        packet=v.PACKET, offer=v.MANIFEST, rights=v.GRANT, original=original,
        supplement=supplement, original_packet=v.f.PACKET, subset=v.RETURN, kind="definition",
        grant_register=pin(encode(grant)), verified=2, admitted=2, retained=2,
        counts=dict(admitted=2), files=files, audit=t.put(folder, "audit.json", encode(decisions)),
        content=content, replay={k: CHECKS[k] for k in ("source", "owner")},
        traversal={k: CHECKS[k] for k in ("a", "b")}, dependency_review=evidence,
        license="Apache-2.0", teacher=None, vocab_measurement=pin(vocab.read_bytes()),
        uses=["source_lm"], review="GREEN", training=False, release=False)
    roles["source_alphacentauridefinitions"] = t.put(folder, "manifest.json", encode(definition) + b"\n")
    guard()
    return dict(roles=roles, grant=grant, proof=pair_grant, verification=audit,
                dependency_review=evidence, training=False, release=False, teacher=None)
