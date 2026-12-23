"""Read back committed positive member references from both frozen stores."""

import json
import re
from . import scale_store as s
from .delivery import guard, json_bytes, pin, require, t

COUNTS = {"init": 2870, "range": 517}
HEX = re.compile("[a-f0-9]{64}")
REF = re.compile("[a-zA-Z0-9:_-]{1,32}[a-f0-9]{64}")


def readback():
    guard()
    s.guard()
    entries, parents, views = {}, {}, {}
    for cohort, size in COUNTS.items():
        for prefix, role in (("", "whole"), ("source_", "source")):
            label = prefix + cohort
            a, b = s.paths(label)
            raw = t.read(a, "manifest.json")
            require(
                raw == t.read(b, "manifest.json") and pin(raw) == s.OFFERS[label]["pin"]
            )
            m = json.loads(raw)
            require(
                m["review"] == "GREEN"
                and m["admitted"] == size
                and not m["training"]
                and not m["release"]
                and m["teacher"] is None
            )
            parts = {}
            for name in ("direct.jsonl", "ancestry.jsonl"):
                data = t.read(a, name)
                require(data == t.read(b, name) and pin(data) == m["files"][name])
                parts[name] = data
            chosen = {}
            ids = set()
            for i, (a1, d1) in enumerate(
                zip(
                    parts["ancestry.jsonl"].splitlines(),
                    parts["direct.jsonl"].splitlines(),
                    strict=True,
                )
            ):
                if i % 512 == 0:
                    guard()
                uid, member, source, receipt = json.loads(a1)
                kind, key, x, y = json.loads(d1)
                require(
                    kind == role
                    and key == uid == pin((x + y).encode())
                    and uid not in chosen
                )
                require(
                    HEX.fullmatch(receipt)
                    and REF.fullmatch(member)
                    and REF.fullmatch(source)
                )
                require(member not in ids)
                ids.add(member)
                chosen[uid] = source
            require(len(chosen) == size)
            views[label] = chosen
            parents[label] = dict(
                parent=pin(raw),
                offer=m["offer"],
                role=role,
                count=size,
                ancestry=m["files"]["ancestry.jsonl"],
            )
            entries[label + ".jsonl"] = parts["ancestry.jsonl"]
        require(views[cohort].keys() == views["source_" + cohort].keys())
    differences = sum(
        value != views["source_" + k][uid]
        for k in COUNTS
        for uid, value in views[k].items()
    )
    entries["parents.json"] = json_bytes(
        dict(
            parents=parents,
            fields=["content_sha256", "example_id", "source_id", "receipt_sha256"],
            uses=[],
            training=False,
            release=False,
        )
    )
    s.guard()
    guard()
    return entries, dict(
        purpose="retained-member-reference-only",
        records=2 * sum(COUNTS.values()),
        paired_source_id_differences=differences,
        grants=0,
    )
