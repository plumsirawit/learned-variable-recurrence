"""Bind definition-only review to both local Lean receipts and exact source grants."""

import json
from collections import Counter
from pathlib import Path
from . import definition_replay as replay, transport as t
from .admission import screened
from .digest_offer import check, pin, encode


def checked(private, guard, mode, digest, tasks):
    raw = t.read(private, "checked77-" + mode + ".json")
    check(pin(raw) == digest)
    receipt = json.loads(raw)
    check(
        receipt["mode"] == mode
        and not receipt["uses"]
        and not receipt["training_authorization"]
    )
    check(
        receipt["library"]
        == "52460d098d497cd6a471b6820fdbff1fb1079d18feb46e6293b457d7e583f491"
    )
    check(
        receipt["engine"]
        == pin(
            encode(
                [
                    replay.ENGINE,
                    replay.REGISTER,
                    receipt["library"],
                    pin(Path(replay.__file__).read_bytes()),
                    pin(Path(replay.cmd.__file__).read_bytes()),
                    mode,
                ]
            )
        )
    )
    root = t.private(private / ("definition-checks-" + receipt["engine"]))
    raw = t.read(root, receipt["receipt"] + ".json")
    check(pin(raw) == receipt["receipt"])
    data = json.loads(raw)
    check(data["results"].keys() == tasks.keys() and len(data["native"]) == receipt["modules"])
    verified = set()
    for path, d in data["results"].items():
        guard()
        if d["status"] not in ("ok", "partial"):
            check(not d["ok"])
            continue
        out = t.read(root, d["output"])
        check(pin(out) == d["output"] and replay.compare(out, mode, tasks[path]) == d["ok"])
        if mode == "owner":
            check(
                path in d["native"] and all(data["native"][k]["eligible"] for k in d["native"])
            )
        check(verified.isdisjoint(d["ok"]))
        verified.update(d["ok"])
    check(len(verified) == receipt["matched"])
    return verified


def export(private, guard, formal, vocab, pins, suffix):
    from tokenizers import Tokenizer

    check(suffix in ("c", "d") and set(pins) == {"source", "owner"})
    check(
        pin(vocab.read_bytes())
        == "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"
    )
    tok = Tokenizer.from_file(str(vocab))
    _, _, tasks = replay.inputs(private, guard)
    passed = checked(private, guard, "owner", pins["owner"], tasks) & checked(
        private, guard, "source", pins["source"], tasks
    )
    doc = (replay.HARNESS.parents[1] / "reports/track_e/extended76.json").read_bytes()
    check(pin(doc) == replay.REGISTER)
    grants = json.loads(doc)["source_only"]
    output = {}
    seen = set()
    for scope, entry in sorted(grants.items()):
        r = entry["report"]
        label = "geometrydefinitions" + scope
        folder = t.directory(private, "dense_" + label + "_" + suffix)
        audit = {}
        rows = []
        origins = []
        content = 0
        for path in sorted(tasks):
            for name, item in sorted(tasks[path].items()):
                if item["group"] != scope:
                    continue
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
        source, batch, _, original, supplement = replay.grants.geo.offer(private, scope)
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
            license="Apache-2.0",
            teacher=None,
            vocab_measurement=pin(vocab.read_bytes()),
            uses=["source_lm"],
            review="GREEN",
            training=False,
            release=False,
        )
        output[label] = t.put(folder, "manifest.json", encode(manifest) + b"\n")
        print(label, manifest["counts"], content, output[label], flush=True)
    return output
