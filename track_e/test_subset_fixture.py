from dataclasses import replace
import unittest
from .wire import Reject, identity
from .subset_fixture import fixture, verify_mock, SCOPE


class Subset(unittest.TestCase):
    def test_zero_use(self):
        r, d, p = fixture()
        for t in (100, 499):
            self.assertEqual(
                verify_mock(r, d, p, t),
                dict(fixture=True, selected=4, families=2, eligible=0, uses=[]),
            )
        for t in (99, 500, True):
            with self.assertRaises(Reject):
                verify_mock(r, d, p, t)
        d.update(approved=[], subset=identity([identity(r), SCOPE, []]))
        self.assertEqual(verify_mock(r, d, replace(p, receipt=identity(d)), 100)["selected"], 0)

    def test_stale_or_incomplete(self):
        r, d, p = fixture()
        for k, v in dict(
            scope="train",
            epoch=4,
            audit_complete=False,
            coverage="a" * 64,
            policy="b" * 64,
            method="c" * 64,
            custodian="d" * 64,
            issued=200,
            expires=700,
            subset="e" * 64,
            rejection_reason="unexpected",
        ).items():
            with self.subTest(field=k), self.assertRaises(Reject):
                change = dict(d, **{k: v})
                verify_mock(r, change, replace(p, receipt=identity(change)), 150)
        for k in ("producer", "consumer", "rights", "render", "batch"):
            with self.assertRaises(Reject):
                verify_mock(dict(r, **{k: "b" * 64}), d, p, 150)
        with self.assertRaises(Reject):
            verify_mock(r, d, replace(p, ends=90 + 7 * 86400 + 1), 150)

    def test_family_integrity(self):
        r, d, p = fixture()
        for subset in (
            d["approved"][:-1],
            d["approved"] * 2,
            ["unknown"],
            list(reversed(d["approved"])),
        ):
            change = dict(d, approved=subset)
            change["subset"] = identity(
                [identity(r), SCOPE, [row for row in r["candidates"] if row["handle"] in subset]]
            )
            with self.assertRaises(Reject):
                verify_mock(r, change, replace(p, receipt=identity(change)), 140)
        r["candidates"][0]["content"] = "e" * 64
        with self.assertRaises(Reject):
            verify_mock(r, d, p, 140)
