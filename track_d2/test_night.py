import unittest
from .prefix_audit import signature


class Night(unittest.TestCase):
    def test_identity(self):
        def log(n, a="propext", pretty=None):
            return f"'{n}' depends on axioms: [{a}]\n{pretty or n}.{{u_1}} (x : Nat) : x = x\n"

        orig, fresh = (signature(log("X." + n), n) for n in ("a", "a_b"))
        self.assertEqual(orig[0], "pass")
        self.assertEqual(orig, fresh)
        self.assertNotEqual(orig, signature(log("X.a").replace("x = x", "x = 0"), "a"))
        self.assertEqual(signature(log("X.a", pretty="X.abc"), "a")[0], "missing_type")
        self.assertEqual(signature(log("X.a", "sorryAx"), "a")[0], "blocked_axiom")
        self.assertEqual(signature(log("X.ab"), "a")[0], "wrong_name")
        self.assertEqual(signature("", "a")[0], "missing_axioms")
