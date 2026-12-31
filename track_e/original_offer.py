"""Rebuild a pinned conditional offer. Export only positively screened original proofs."""

from collections import Counter
import io
import json
import os
from pathlib import Path
import re
import sys

import pyarrow as pa
import pyarrow.parquet as pq

from . import admission, evidence_join as ej, screen_subset, wire, digest_offer
from .original import OFFER, REPLAY, pinned, originals, profile, directory
from .digest_offer import check, encode, pin
from .evidence_join import digest, identity

VERIFIED = "54d243b401771c8b93dc3e20411f111c4f09f145de4e865804fbc500612a9398"


def grants(g, m, c, offer=OFFER, use="proof_supervision"):
    return _grants(g, m, c, offer, use, "Apache-2.0")


def _grants(g, m, c, offer, use, license_id):
    check(license_id in ("Apache-2.0", "MIT"))
    check(use in ("proof_supervision", "source_lm"))
    nodes = g["nodes"]
    for k, n in nodes.items():
        check(digest(n) == k and n["review"] == "GREEN" and n["license"] == license_id)
        check(n["uses"] == [use] and n["objections"] is False and n["unauthorized"] is False)
    root = nodes[g["root"]]
    check(root["role"] == "batch" and root["sha256"] == offer)
    ev = root["evidence"]
    check(ev["review_scope"] == use)
    check(
        ev["required_consumer_subset"] == m["exclusion_digest"] and ev["licenses"] == c["licenses"]
    )
    check(not ev["publication"] and not ev["training_authorization"])
    (key,) = root["parents"]
    s = nodes[key]
    check(
        s["role"] == "supervision"
        and s["method"] == "original"
        and s["evidence"]["teacher"] is None
    )
    check(s["sha256"] == next(f["sha256"] for f in m["files"] if f["path"] == "examples.parquet"))
    check(set(nodes) == {g["root"], key, *s["parents"]})
    sources = {}
    for k in s["parents"]:
        n = nodes[k]
        ev = n["evidence"]
        r = ev["review"]
        sid = ev["source_id"]
        check(n["role"] == "source" and not n["parents"] and sid not in sources)
        check(identity("source", r) == sid and n["sha256"] == r["review"]["sha256"])
        check(
            r["teacher"] is None and r["grant"] == ev["license_key"] and r["grant"] in c["licenses"]
        )
        sources[sid] = r
    return sources


def render(q, raw, x, r):
    start, end = x["offsets"]
    b = q["row"]["syntax"]["assignment"][1]
    head, body = raw[start:b].decode(), raw[b:end].decode()
    env = identity("environment", r["environment"])
    pid = identity(
        "problem", dict(source=raw[:b].decode() + " by sorry", target=x["name"], environment=env)
    )
    proof = identity("proof", dict(problem=pid, term=body))
    eid = q["example_id"]
    e = dict(
        example_id=eid,
        kind="proof",
        family_id=q["evidence"]["family"],
        environment_id=env,
        input_lean=head,
        target_lean=body,
        problem_id=pid,
        proof_id=proof,
    )
    a = dict(
        example_id=eid,
        source_id=q["source_id"],
        source_revision=x["revision"],
        location=f'{x["path"]}#{start}-{end}',
        rights="Apache-2.0",
        permitted_use="proof_supervision",
        split="quarantine",
        exclusion="consumer_subset_required",
        teacher="none",
        semantic_review="formal_origin",
        original_sha256=x["declaration"],
        rendered_sha256=digest([head, body]),
        context_sha256=x["prefix"],
        checker_environment=env,
        result="valid",
        axioms=encode(x["axioms"]).decode(),
        receipt_sha256=q["receipt_sha256"],
    )
    return e, a, ej.receipt_object(q)


def tables(m, rows):
    # This profile uses span receipts. Generic v1 admission expects problem/proof
    # IDs inside the receipt. Bind these through the reproduced example ID instead.
    rows.sort(key=lambda t: t[0]["example_id"])
    examples, audits, receipts = zip(*rows)
    for e, a, r in rows:
        check(
            admission.example_id(e, a, m["render_policy_id"])
            == e["example_id"]
            == r["example_id"]
            == a["example_id"]
        )
        check(digest(r) == a["receipt_sha256"] and e["environment_id"] in m["environment_pins"])
        check(m["source_revisions"][a["source_id"]] == a["source_revision"])
    check(len({e["family_id"] for e in examples}) == m["counts"]["families"])
    data = {"evidence.json": encode(receipts) + b"\n"}
    for name, values in zip(wire.FILES, (examples, audits)):
        schema = pa.schema(
            [pa.field(k, pa.string(), nullable=k in wire.NULLABLE) for k in wire.FILES[name]]
        )
        buf = io.BytesIO()
        pq.write_table(pa.Table.from_pylist(list(values), schema=schema), buf, compression="zstd")
        data[name] = buf.getvalue()
    for f in m["files"]:
        payload = data[f["path"]]
        check(pin(payload) == f["sha256"] and len(payload) == f["bytes"] and len(rows) == f["rows"])


def clean_checked_original(text, label="init"):
    # This exception applies only to exact authenticated AST-replayed originals.
    # Screen a copy for formal application operators. Never change emitted bytes.
    if label == "stdmap":
        text = text.replace(" |>.", " .")
    if re.search(r"<\|[^\n]*\|>|>\||<\|\w+\|", text):
        return False
    if label == "range":
        text = re.sub(r"(?<=[\w)*<])\.\.\.(?=[\w(=*<])", " ", text)
    return admission.screened(re.sub(r"<\||\|>", " ", text))


def lengths(rows, decisions, vocab):
    # Inventory arithmetic only, including rejected *candidate* declarations.
    # No fit, saved IDs, protected inputs or student access.
    from tokenizers import Tokenizer

    check(
        pin(vocab.read_bytes())
        == "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"
    )
    tok = Tokenizer.from_file(str(vocab))
    totals = {}
    for e, _, _ in rows:
        bucket = totals.setdefault(decisions[e["example_id"]], Counter())
        bucket["records"] += 1
        bucket["input"] += len(tok.encode(e["input_lean"]).ids)
        bucket["answer"] += len(tok.encode(e["target_lean"] or "").ids)
    return totals


def recover(base, private, accepted, label):
    pins = profile(label)
    replay = pins.get("replay", VERIFIED)
    offer = pins["offer"]
    parser = pins["parser"]
    runs = ("proof_c", "proof_d") if label == "init" else (f"full_{label}_a", f"full_{label}_b")
    report = Path(__file__).resolve().parents[1] / "reports/track_e"
    if label in ("replaycore", "replaypartial"):
        register, key = "screening4.json", "screening4"
    elif label == "volume":
        register, key = "screening3.json", "screening3"
    else:
        register, key = "screening2.json", "screened_offers"
    reg = pinned(
        report / register,
        json.loads((report / "lineage.json").read_bytes())[key]["sha256"],
    )[label]
    allowed = screen_subset.load(
        accepted / label, private / "screening2" / (ej.SLOTS[label] + ".json"), reg
    )
    records = {
        r["handle"]: r
        for r in digest_offer.validate(
            reg["offer"], (accepted / label / "screen.jsonl.gz").read_bytes()
        )
    }
    jobs = list(originals(base, private, label))
    _, _, c, m, g = jobs[0]
    wire.manifest((directory(private, label) / "manifest.json").read_bytes(), dict(m, sha256=offer))
    check(m["exclusion_digest"] == reg["subset"] and pa.__version__ == "20.0.0")
    sources = grants(g, m, c, offer)
    rows = []
    for raw, qs, _, _, _ in jobs:
        for q in qs:
            u = q["evidence"]["handle"]
            x, r, file = ej.match(q, records.pop(u), c)
            check(sources[q["source_id"]]["review"] == file)
            ej.reconstruct(q, x, r, file, raw, [])
            rows.append(render(q, raw, x, r))
    check(all(r["role"] == "context_only" for r in records.values()))
    check(set(sources) == {a["source_id"] for _, a, _ in rows})
    tables(m, rows)
    ids = [e["example_id"] for e, _, _ in rows]
    for job in runs:
        audit = pinned(private / job / "receipt.json", replay)
        check(
            pinned(private / job / "ids.json", audit["ids"]) == ids
            and audit["count"] == len(set(ids))
        )
        check(audit["offer"] == offer and audit["parser"] == parser and audit["tool"] == REPLAY)
    return rows, allowed, reg, c, m, g


def build(base, private, accepted, out, vocab, label="init"):
    rows, allowed, reg, c, m, g = recover(base, private, accepted, label)
    pins = profile(label)
    replay = pins.get("replay", VERIFIED)
    offer = pins["offer"]
    parser = pins["parser"]
    positive = []
    provenance = []
    decisions = {}
    exceptions = 0
    seen = set()
    duplicate = 0
    held = 0
    for e, a, r in rows:
        eid = e["example_id"]
        if r["handle"] not in allowed:
            decisions[eid] = "outside_positive_subset"
            continue
        check(allowed.pop(r["handle"]) == r["binding"])
        x, y = e["input_lean"], e["target_lean"]
        if not all(clean_checked_original(t, label) for t in (x, y)):
            decisions[eid] = "lexical_hold"
            held += 1
            continue
        if a["original_sha256"] in seen:
            decisions[eid] = "duplicate_text"
            duplicate += 1
            continue
        seen.add(a["original_sha256"])
        exceptions += int(not all(map(admission.screened, (x, y))))
        u = pin((x + y).encode())
        check(u == a["original_sha256"])
        decisions[eid] = "admitted"
        positive.append(["whole", u, x, y])
        provenance.append([u, e["example_id"], a["source_id"], a["receipt_sha256"]])
    check(not allowed and len({r[1] for r in positive}) == len(positive))
    counts = lengths(rows, decisions, vocab)
    out.mkdir(mode=0o700)
    (out / "audit.json").write_bytes(encode(decisions))
    files = {}
    for name, items in [("direct.jsonl", positive), ("ancestry.jsonl", provenance)]:
        data = b"".join(encode(x) + b"\n" for x in items)
        (out / name).write_bytes(data)
        files[name] = pin(data)
    result = dict(
        batch=m["batch_id"],
        producer=m["producer_commit"],
        offer=offer,
        rights=pins["rights"],
        subset=reg["subset"],
        parser=parser,
        replay=replay,
        verified=len(rows),
        retained=reg["retained"],
        admitted=len(positive),
        operators=exceptions,
        duplicate_text=duplicate,
        lexical_hold=held,
        audit=digest(decisions),
        inventory=counts,
        vocab_measurement=pin(vocab.read_bytes()),
        files=files,
        teacher=None,
        review="GREEN",
        uses=["proof_supervision"],
        training=False,
        release=False,
    )
    (out / "manifest.json").write_bytes(encode(result) + b"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    os.umask(0o077)
    build(*map(Path, sys.argv[1:6]), *sys.argv[6:])
