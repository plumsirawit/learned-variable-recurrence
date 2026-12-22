import json
import unittest

from . import foundation_notation as notation, review81 as review
from .digest_offer import encode, pin


class ReviewTests(unittest.TestCase):
    def test_exact_exceptions(self):
        self.assertEqual(len(notation.FILES), 8)
        for path in notation.FILES:
            with self.assertRaises(ValueError):
                notation.imports(path, b"module\nimport Lean\n")
        self.assertIsNone(notation.imports("Other.lean", b"module\nimport Lean\nmacro_rules\n"))

    def test_receipts_and_roles(self):
        root = review.paired79.e.REPORTS
        ledger = json.loads((root / "lineage.json").read_bytes())
        graph = ledger["release_verification_81"]
        self.assertEqual(pin((root / "intake81.json").read_bytes()), graph["registry"])
        self.assertEqual(set(graph["projects"]), set(review.LANES))
        for name, entry in graph["projects"].items():
            r = entry["review"]
            self.assertEqual(r["lanes"], review.LANES[name])
            self.assertEqual(pin(encode(r)), entry["claims"])
            for lane, report in r["reports"].items():
                self.assertEqual(pin(encode(report)), r["lanes"][lane])
                self.assertEqual(report["passed"], report["submitted"])
                self.assertTrue(report["finished"])
            for label, decision in r["decisions"].items():
                self.assertEqual(decision["ready"] + sum(decision["holds"].values()), decision["selected"])
                for role, use in (("source_", "source_lm"), ("proof_", "proof_supervision")):
                    node = ledger[role + label]
                    self.assertEqual(graph["roles"][role + label], node["manifest"])
                    doc = node["decision"]
                    self.assertEqual(doc["uses"], [use])
                    self.assertEqual(doc["admitted"], decision["ready"])
                    self.assertEqual(doc["replay"][:-2], r["evidence"][label])
                    self.assertFalse(doc["teacher"] or doc["release"] or doc["training"])

    def test_definition_scope(self):
        d = review.foundation_definitions
        main, supplement = d.offer()
        self.assertNotEqual(main, supplement)
        self.assertEqual(len(main), 64)
        self.assertEqual(len(supplement), 64)
