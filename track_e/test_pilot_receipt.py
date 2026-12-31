"""Full-size invented candidate population. Ephemeral keys never leave process memory."""

import copy
from dataclasses import replace
from datetime import datetime
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from .pilot_receipt import DOMAIN, ROLE, SCOPE, Rejected, Trust, digest, encode, scope, verify


def key(*parts):
    return digest(encode(["fixture", *parts]))


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.secret = Ed25519PrivateKey.generate()
        cls.public = cls.secret.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        policy = scope()
        cls.end = int(datetime.fromisoformat(policy["administrative_cutoff_utc"]).timestamp())
        rows = []
        for i in range(3431):
            k = i % 3374
            rows.append(
                dict(
                    handle=key("handle", i),
                    family=key("family", k // 2),
                    type_key=key("type", k),
                    binding=key("binding", i),
                    role=ROLE if i < 3420 else "context_only",
                )
            )
        cls.strict = rows[:3420]
        cls.context = rows[3420:]
        cls.req = dict(
            profile=policy["profile"],
            scope=SCOPE,
            candidate=policy["candidate_sha256"],
            bundle=key("bundle"),
            rows=sorted(rows, key=lambda r: r["handle"]),
        )
        cls.approved = [r for r in cls.strict if r["family"] == cls.context[0]["family"]]
        cls.pins = Trust(
            key("authority"),
            key("bundle"),
            "",
            "",
            key("coverage"),
            digest(cls.public),
            8,
            cls.end - 604000,
            cls.end,
        )

    def case(self, selected=None, request=None, **changes):
        req = encode(self.req if request is None else request)
        chosen = sorted(self.approved if selected is None else selected, key=lambda r: r["handle"])
        body = dict(
            profile=self.req["profile"],
            authority=self.pins.authority,
            request=digest(req),
            bundle=self.pins.bundle,
            coverage=self.pins.coverage,
            issued=self.end - 100,
            expires=self.end,
            epoch=8,
            role=ROLE,
            approved=[r["handle"] for r in chosen],
            subset=digest(encode([digest(req), ROLE, chosen])),
            audit_complete=True,
        )
        body.update(changes)
        receipt = encode(body)
        return dict(
            request=req,
            receipt=receipt,
            signature=self.secret.sign(DOMAIN + receipt),
            public_key=self.public,
            pins=replace(self.pins, request=digest(req), receipt=digest(receipt)),
            now=self.end - 80,
            revoked=frozenset(),
        )

    def test_full_empty_partial(self):
        for chosen in (self.strict, [], self.approved):
            result = verify(**self.case(chosen))
            self.assertEqual(result["selected"], len(chosen))
            self.assertFalse(
                result["eligible"] or result["uses"] or result["training_authorization"]
            )
        for group in (self.approved[:-1], self.strict + self.context, self.approved * 2):
            with self.assertRaises(Rejected):
                verify(**self.case(group))

    def test_trust_channel(self):
        args = self.case()
        for field, value in [
            ("signature", bytes(64)),
            ("receipt", args["receipt"] + b" "),
            ("request", b"{}"),
            ("public_key", bytes(32)),
            ("now", True),
            ("now", self.end),
            ("now", self.end - 101),
            ("pins", replace(args["pins"], ends=self.end + 1)),
            ("pins", replace(args["pins"], epoch=9)),
        ]:
            with self.subTest(field), self.assertRaises(Rejected):
                verify(**{**args, field: value})
        for x in (
            args["pins"].bundle,
            args["pins"].request,
            args["pins"].receipt,
            self.context[0]["binding"],
        ):
            with self.assertRaises(Rejected):
                verify(**{**args, "revoked": frozenset([x])})

    def test_signed_bad_receipts(self):
        for changes in (
            dict(coverage=key("other")),
            dict(audit_complete=False),
            dict(audit_complete=1),
            dict(role="pretraining"),
            dict(epoch=True),
            dict(issued=self.end),
            dict(expires=self.end + 1),
            dict(nearest=key("not-permitted")),
            dict(approved=[key("unknown")]),
            dict(subset=key("wrong")),
            dict(authority=key("new")),
        ):
            with self.assertRaises(Rejected):
                verify(**self.case(**changes))
        args = self.case()
        receipt = args["receipt"].replace(b"{", b'{"audit_complete":true,', 1)
        with self.assertRaises(Rejected):
            verify(
                **{
                    **args,
                    "pins": replace(args["pins"], receipt=digest(receipt)),
                    "receipt": receipt,
                    "signature": self.secret.sign(DOMAIN + receipt),
                }
            )

    def test_population(self):
        for change in ("candidate", "missing", "duplicate", "role", "family", "leak", "types"):
            req = copy.deepcopy(self.req)
            rows = req["rows"]
            first = next(r for r in rows if r["handle"] == self.context[0]["handle"])
            if change == "candidate":
                req["candidate"] = key("wrong")
            elif change == "missing":
                rows.pop()
            elif change == "duplicate":
                rows[0] = rows[1]
            elif change == "role":
                first["role"] = ROLE
            elif change == "family":
                first["family"] = key("other")
            elif change == "leak":
                first["text"] = "unwanted"
            elif change == "types":
                first["type_key"] = key("unlinked")
            with self.subTest(change), self.assertRaises(Rejected):
                verify(**self.case(request=req))
