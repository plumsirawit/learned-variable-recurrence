"""Offline return-path checks. No protected reader, trust bootstrap or admission API."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

SCOPE_FILE = Path(__file__).resolve().parents[1] / "reports/track_e/pilot_scope.json"
SCOPE = "bbd0e8a9c0f14f5e62694d9f65ca22d10cfafb63b430ca97d1796ac77b59d516"
ROLE = "proof_supervision"
DOMAIN = b"lvr-independent-screen/1/decision\0"
LIMIT = 4 << 20


class Rejected(ValueError):
    """Only static diagnostic codes cross this boundary."""


def check(ok, message):
    if not ok:
        raise Rejected(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode()


def decode(data):
    check(type(data) is bytes and 0 < len(data) <= LIMIT, "size")
    try:
        result = json.loads(data.decode("ascii"))
        # Equality rejects duplicate keys, alternative encodings and trailing fields.
        check(encode(result) == data, "canonical")
    except (ValueError, RecursionError, OverflowError):
        raise Rejected("encoding") from None
    return result


def fields(obj, names):
    check(type(obj) is dict and set(obj) == set(names.split()), "fields")


def hash_value(x):
    return type(x) is str and bool(re.fullmatch("[a-f0-9]{64}", x))


@dataclass(frozen=True)
class Trust:
    # Supplied by an independent approval channel, never taken from producer data.
    authority: str
    bundle: str
    request: str
    receipt: str
    coverage: str
    public_key_digest: str
    epoch: int
    starts: int
    ends: int


def scope():
    b = SCOPE_FILE.read_bytes()
    check(digest(b) == SCOPE, "policy")
    return json.loads(b)


def membership(rows, policy):
    check(type(rows) is list and len(rows) == policy["linked_records"], "population")
    types = {}
    strict = Counter()
    lookup = {}
    for r in rows:
        fields(r, "handle family type_key binding role")
        check(
            all(hash_value(r[k]) for k in ("handle", "family", "type_key", "binding")), "identity"
        )
        h, family, k = r["handle"], r["family"], r["type_key"]
        check(h not in lookup and r["role"] in (ROLE, "context_only"), "member")
        check(types.setdefault(k, family) == family, "split_type")
        if r["role"] == ROLE:
            strict[k] += 1
        lookup[h] = r
    check(
        list(lookup) == sorted(lookup) and len({r["binding"] for r in rows}) == len(rows), "order"
    )
    check(
        len(strict) == policy["strict_types"]
        and sum(strict.values()) == policy["strict_records"]
        and strict.keys() == types.keys(),
        "roles",
    )
    return lookup


def verify(request, receipt, signature, public_key, pins, *, revoked, now=None):
    """Check two canonical byte strings using independently authenticated current pins.

    The trusted caller supplies time only in tests. No handle list is returned.
    The approval service owns single-use state and the current revocation epoch.
    """
    policy = scope()
    moment = int(time.time()) if now is None else now
    cutoff = int(datetime.fromisoformat(policy["administrative_cutoff_utc"]).timestamp())
    check(
        isinstance(pins, Trust) and type(revoked) is frozenset and all(map(hash_value, revoked)),
        "trust",
    )
    roots = (
        SCOPE,
        policy["candidate_sha256"],
        pins.authority,
        pins.bundle,
        pins.request,
        pins.receipt,
        pins.coverage,
        pins.public_key_digest,
    )
    check(all(map(hash_value, roots)) and not revoked.intersection(roots), "revocation")
    check(
        all(type(i) is int for i in (moment, pins.epoch, pins.starts, pins.ends))
        and pins.epoch >= 0
        and cutoff - policy["window_seconds"] <= pins.starts <= moment < pins.ends <= cutoff
        and pins.ends - pins.starts <= policy["window_seconds"],
        "window",
    )
    check(
        type(public_key) is bytes
        and len(public_key) == 32
        and digest(public_key) == pins.public_key_digest
        and type(signature) is bytes
        and len(signature) == 64,
        "key",
    )
    check(
        type(receipt) is bytes and len(receipt) <= LIMIT and digest(receipt) == pins.receipt,
        "receipt",
    )
    try:
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, DOMAIN + receipt)
    except (InvalidSignature, ValueError):
        raise Rejected("signature") from None
    check(
        type(request) is bytes and len(request) <= LIMIT and digest(request) == pins.request,
        "request",
    )
    req = decode(request)
    fields(req, "profile scope candidate bundle rows")
    check(
        req["profile"] == policy["profile"]
        and req["scope"] == SCOPE
        and req["candidate"] == policy["candidate_sha256"]
        and req["bundle"] == pins.bundle,
        "request_binding",
    )
    rows = membership(req["rows"], policy)
    result = decode(receipt)
    fields(
        result,
        "profile authority request bundle coverage issued expires epoch role approved subset audit_complete",
    )
    check(
        result["profile"] == policy["profile"]
        and result["role"] == ROLE
        and result["audit_complete"] is True
        and all(
            result[k] == getattr(pins, k) for k in ("authority", "request", "bundle", "coverage")
        ),
        "binding",
    )
    check(
        all(type(result[k]) is int for k in ("issued", "expires", "epoch"))
        and result["epoch"] == pins.epoch
        and pins.starts <= result["issued"] <= moment < result["expires"] <= pins.ends,
        "validity",
    )
    ids = result["approved"]
    check(
        type(ids) is list
        and len(ids) <= policy["strict_records"]
        and all(hash_value(i) and i in rows for i in ids)
        and ids == sorted(set(ids)),
        "subset",
    )
    ids_set = set(ids)
    selected = [rows[i] for i in ids]
    check(all(r["role"] == ROLE for r in selected), "context")
    selected_families = {r["family"] for r in selected}
    check(
        all(
            r["handle"] in ids_set
            for r in rows.values()
            if r["role"] == ROLE and r["family"] in selected_families
        ),
        "partial_family",
    )
    subset = digest(encode([pins.request, ROLE, selected]))
    check(
        subset == result["subset"]
        and subset not in revoked
        and all(
            revoked.isdisjoint((r["handle"], r["family"], r["type_key"], r["binding"]))
            for r in rows.values()
            if r["family"] in selected_families
        ),
        "subset_binding",
    )
    return dict(
        receipt_verified=True,
        selected=len(ids),
        families=len(selected_families),
        eligible=0,
        uses=[],
        training_authorization=False,
        release_approved=False,
    )
