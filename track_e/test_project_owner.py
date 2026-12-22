from unittest import TestCase
from . import project_export as ex, project_owner as own
from .digest_offer import pin, encode


class OwnerTests(TestCase):
    def setUp(self):
        self.module = "Demo.Alpha"
        self.path = "Demo/Alpha.lean"
        self.wanted = {"example1": [pin(encode([1])), ["propext"], "example-id"]}

    def run_case(self, owner="Demo.Alpha", imports=None, ty=None, ax=None):
        raw = (
            b"IMPORTS "
            + encode(imports or ["Init", self.module])
            + b"\nOWNER "
            + encode(["example1", owner, ty or [1], ax or ["propext"]])
            + b"\nCOMPLETE\n"
        )
        return own.parse(raw, self.wanted, self.module, {self.path: True})

    def test_exact(self):
        result = self.run_case()
        self.assertEqual(result["ok"], ["example-id"])
        self.assertEqual(result["native"], [self.path])

    def test_untrusted_modules_and_mismatches(self):
        for kw in [
            dict(owner="Demo.Beta"),
            dict(imports=["Init"]),
            dict(imports=[self.module, "Demo.Bad"]),
            dict(imports=[self.module, "BrownianMotion.One"]),
            dict(ty=[2]),
            dict(ax=["sorryAx"]),
        ]:
            with self.subTest(kwargs=kw):
                with self.assertRaises(ValueError):
                    self.run_case(**kw)

    def test_dependency_rights(self):
        path = "Nyll/Algebra/Test.lean"
        text = "Copyright 2026. Released under Apache 2.0"
        self.assertTrue(ex.native_grant("Nyll", path, text, ""))
        for raw, notice in [
            (text, path),
            ("no grant", ""),
            (text + " no commercial use", ""),
            (text + " github.com/third/party", ""),
        ]:
            with self.subTest(raw=raw):
                self.assertFalse(ex.native_grant("Nyll", path, raw, notice))
        self.assertFalse(ex.native_grant("Nyll", "Nyll/../Bad.lean", text, ""))
        self.assertFalse(
            ex.native_grant(
                "DifferentialGeometry", "DifferentialGeometry/Geometry/Bad.lean", "", ""
            )
        )
