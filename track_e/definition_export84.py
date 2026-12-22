"""Detached definitions. Keep the exact 117-record corrected grant and failed predecessor."""

from collections import Counter
from . import definition_owner84 as owner, definition_check84 as replay, transport as t
from . import definitions83 as failed
from .admission import screened
from .digest_offer import check, pin, encode


def export(private, guard, formal, vocab, suffix):
    pins = owner.PINS
    from tokenizers import Tokenizer

    check(suffix in ("c", "d") and set(pins) == {"source", "owner"})
    check(
        pin(vocab.read_bytes())
        == "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"
    )
    tok = Tokenizer.from_file(str(vocab))
    tasks, passed = owner.verify(private, guard)
    r = replay.grant.inputs(private, guard)
    check(pin(encode(r)) == replay.REGISTER)
    seen = set()
    label = "foundationexpansiondefinitions"
    folder = t.directory(private, "dense_" + label + "_" + suffix)
    audit = {}
    rows = []
    origins = []
    content = 0
    for path in sorted(tasks):
        for name, item in sorted(tasks[path].items()):
            guard()
            handle = item["id"]
            text = item["text"]
            digest = pin(text.encode())
            check(handle not in audit)
            if handle not in passed:
                audit[handle] = "verification"
                continue
            if not formal(text) or not screened(text):
                audit[handle] = "formal"
                continue
            if digest in seen:
                audit[handle] = "duplicate"
                continue
            ids = tok.encode(text).ids
            check(ids and tok.decode(ids) == text and len(ids) <= 4096)
            content += len(ids)
            audit[handle] = "admitted"
            seen.add(digest)
            rows.append(["source", digest, text, ""])
            origins.append([digest, handle, item["source"], item["receipt"]])
    check(len(audit) == r["roles"]["source"] and rows)
    files = {
        name: t.put(folder, name, b"".join(encode(x) + b"\n" for x in records))
        for name, records in [("direct.jsonl", rows), ("ancestry.jsonl", origins)]
    }
    source, batch = replay.grant.f.PACKET, replay.grant.f.BATCH
    original, supplement = replay.grant.f.offer()
    manifest = dict(
        batch=batch.replace("e-screen-", "e-source-"),
        producer=r["producer"],
        packet=r["transport"],
        offer=r["manifest"],
        rights=r["grant"],
        original=original,
        supplement=supplement,
        original_packet=source,
        subset=r["positive_return"],
        kind="definition",
        grant_register=replay.REGISTER,
        verified=sum(k in passed for k in audit),
        admitted=len(rows),
        retained=len(audit),
        counts=dict(Counter(audit.values())),
        files=files,
        audit=t.put(folder, "audit.json", encode(audit)),
        content=content,
        replay=pins,
        traversal=owner.c.LANES,
        library=replay.n.BUILD,
        dependency_review=owner.c.HARNESS,
        predecessor=failed.MANIFEST,
        license="Apache-2.0",
        teacher=None,
        vocab_measurement=pin(vocab.read_bytes()),
        uses=["source_lm"],
        review="GREEN",
        training=False,
        release=False,
    )
    return t.put(folder, "manifest.json", encode(manifest) + b"\n")
