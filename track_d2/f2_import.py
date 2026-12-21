"""Track E contract v1. Untrusted rows never flow to tokenization upon receipt."""

from hashlib import sha256
import json
import re

from .f2_data import CHANNELS, formal, goal

# Only D2 may pin an export after split, rights, origin, parser and certificate review.
# An empty registry is intentional while E is inactive.
APPROVED = frozenset()
HASH = re.compile("[a-f0-9]{64}")


def parse(data):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate field")
        return obj

    return json.loads(data, object_pairs_hook=unique)


def exact(obj, fields):
    if type(obj) != dict or set(obj) != set(fields.split()):
        raise ValueError("unexpected fields")


def identities(*values):
    if not all(isinstance(x, str) and HASH.fullmatch(x) for x in values):
        raise ValueError("identity")


def header(r):
    exact(
        r, "schema representation split rows count problems proofs provenance exclusions receipt version"
    )
    if (
        r["schema"] != "proto-f2/1"
        or r["representation"] != "F2"
        or r["split"] != "train"
        or type(r["count"]) != int
        or r["count"] <= 0
        or type(r["version"]) != int
        or r["version"] < 1
    ):
        raise ValueError("manifest")
    identities(*(r[k] for k in ("rows", "problems", "proofs", "provenance", "exclusions", "receipt")))


def inspect(r):
    exact(
        r,
        "id family parent environment evidence origin teacher rights membership parser phase kind prompt target",
    )
    identities(
        *(
            r[k]
            for k in (
                "id",
                "family",
                "parent",
                "environment",
                "evidence",
                "rights",
                "membership",
                "parser",
            )
        )
    )
    if r["origin"] not in {"human", "symbolic", "teacher", "autoformalized"}:
        raise ValueError("unknown origin")
    if r["origin"] in {"teacher", "autoformalized"}:
        identities(r["teacher"])
    elif r["teacher"] is not None:
        raise ValueError("teacher conflict")
    k = r["kind"]
    x, y = r["prompt"], r["target"]
    if k not in CHANNELS or not formal(x) or not isinstance(y, str):
        raise ValueError("channel")
    if k in ("state", "action") and not goal(x):
        raise ValueError("invalid state")
    if k in ("source", "whole", "segment") and not re.match(r"^(theorem|lemma)\s", x):
        raise ValueError("declaration")
    if k == "definition" and not x.startswith(("def ", "abbrev ", "inductive ", "structure ")):
        raise ValueError("definition")
    required = {
        "whole": "local_terminal",
        "segment": "local_terminal",
        "action": "local_transition",
        "state": "checked_transition",
    }.get(k, "formal_source")
    if r["phase"] != required:
        raise ValueError("wrong evidence level")
    if k in ("whole", "segment", "state", "action"):
        if not formal(y):
            raise ValueError("bad target")
    elif y:
        raise ValueError("unexpected payload")


def load(manifest, rows):
    # Caller supplies immutable bytes, never paths or import commands from a manifest.
    if sha256(manifest).hexdigest() not in APPROVED:
        raise ValueError("no D2 admission")
    meta = parse(manifest)
    header(meta)
    if sha256(rows).hexdigest() != meta["rows"]:
        raise ValueError("export substitution")
    data = [parse(s) for s in rows.splitlines()]
    if len(data) != meta["count"]:
        raise ValueError("truncation")
    ids = set()
    for r in data:
        inspect(r)
        if r["id"] in ids:
            raise ValueError("duplicate")
        ids.add(r["id"])
    return [(r["kind"], r["prompt"], r["target"]) for r in data]
