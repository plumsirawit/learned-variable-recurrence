"""Synthetic checks for the new pre-module, range and original command paths."""

from pathlib import Path
from unittest import TestCase
from . import legacy_build as legacy, extended_command as command, geometry_grants as grants
from . import extended_link as link, extended_replay as replay


class ExtendedTests(TestCase):
    def test_legacy_dependency(self):
        dep = legacy.dependencies
        a = "import Mathlib.Data.Nat.Basic\n"
        self.assertEqual(dep(legacy.COMB, a), set())
        self.assertEqual(dep(legacy.COMB, a + "import YesMetaZFC.A\n"), {"YesMetaZFC/A.lean"})
        self.assertIsNone(dep(legacy.LOGIC, a))
        for extra in (
            "initialize x",
            "run_cmd x",
            "elab_rules",
            "unsafe def x",
            "import Other",
            "axiom x",
            "import A B",
            "#eval x",
            "macro_rules",
            "private def x := by sorry",
            "module",
            "run_tac x",
        ):
            self.assertIsNone(dep(legacy.COMB, a + extra))
        self.assertEqual(
            legacy.b.closed({"a": None, "b": {"a"}, "c": {"b"}, "d": set()}), {"d": []}
        )

    def test_range_recovery(self):
        v = grants.canonical
        raw = "α b".encode()
        tokens = ["α", "b"]
        self.assertEqual(
            v(raw, 0, 4, [(3, 4), (0, 2), (0, 2), (3, 3)], tokens), ([(0, 2), (3, 4)], 1)
        )
        for ranges in (
            [(0, 2)],
            [(0, 2), (1, 4)],
            [(0, 2), (3, 5)],
            [(0, 2), (4, 3)],
            [(True, 2), (3, 4)],
        ):
            with self.assertRaises(ValueError):
                v(raw, 0, 4, ranges, tokens)
        with self.assertRaises(ValueError):
            v(raw, 0, 4, [(0, 2), (3, 4)], tokens[::-1])

    def test_header(self):
        for keyword in ("lemma", "theorem", "theoremX", "def"):
            raw = (keyword + " foo : True := by trivial").encode()
            a = raw.index(b":=")
            q = {
                "row": {
                    "syntax": {
                        "statement": [0, a],
                        "assignment": [a, a + 2],
                        "term": [a + 3, len(raw)],
                    }
                },
                "example_id": "id",
                "type": [],
            }
            x = {"name": "foo", "offsets": [0, len(raw)], "axioms": []}
            self.assertEqual(
                bool(command.targets(raw, [(q, x)])), keyword in ("theorem", "lemma")
            )
            x["name"] = "bar"
            self.assertFalse(command.targets(raw, [(q, x)]))

    def test_pins(self):
        self.assertEqual(command.pin(command.HARNESS.read_bytes()), command.HARNESS_DIGEST)
        self.assertEqual(len(link.SCOPES), len(replay.PAIRS))
        for name, n, _, digest, *_ in link.SCOPES:
            f = Path(__file__).resolve().parents[1] / "reports/track_e" / f"screening{n}.json"
            self.assertEqual(command.pin(f.read_bytes()), digest)


class HistoricalOwnerTests(TestCase):
    def test_frozen_reader_scope(self):
        from .extended_claims import owner_input_digest
        from .digest_offer import pin
        from unittest.mock import patch

        owner = "de029b8507baa19b680710763ba653749b15ba99188fbc85215f84e5852925ee"
        expected = "65356225859aec3d1689172efceccac64aad69ab012ca5ab90f8363bda18956b"
        current = pin(Path(link.__file__).read_bytes())
        self.assertEqual(owner_input_digest(legacy.COMB, owner, link.__file__), expected)
        self.assertEqual(owner_input_digest(legacy.COMB, "0"*64, link.__file__), current)
        self.assertEqual(owner_input_digest("other", owner, link.__file__), current)
        with patch.object(Path, "read_bytes", return_value=b"bad"):
            with self.assertRaises(ValueError):
                owner_input_digest(legacy.COMB, owner, link.__file__)
