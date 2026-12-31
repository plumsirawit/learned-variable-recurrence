import json
import unittest

from . import math_research as m
from .digest_offer import pin, encode


class ResearchTests(unittest.TestCase):
    def test_require_paired_output_and_ownership(self):
        a = dict(engine="a", status="ok", ok=["x", "y"], output="p")
        b = dict(a, engine="b")
        owner = dict(status="partial", ok=["y"])
        expected = {"x", "y"}
        self.assertEqual(m.agreement(expected, a, b, owner), {"y"})
        for bad in (dict(b, ok=["x"]), dict(b, ok=["y", "y"]),
                    dict(b, output="q"), dict(b, ok=["y", "z"])):
            with self.assertRaises(ValueError):
                m.agreement(expected, a, bad, owner)

    def test_receipt_chain(self):
        graph = json.loads((m.paired79.e.REPORTS / "lineage.json").read_bytes())
        record = graph["release_verification_80"]
        self.assertEqual(pin(encode(record["build_report"])), m.BUILD)
        self.assertEqual(pin(encode(record["review"])), record["claims"])
        self.assertEqual(record["review"]["dependencies"]["reviewed_documents"], m.DOCS)
        self.assertEqual(record["review"]["lanes"], m.LANES)
        for k, digest in m.LANES.items():
            self.assertEqual(pin(encode(record["reports"][k])), digest)
        for k, digest in record["roles"].items():
            entry = graph[k]
            self.assertEqual(entry["manifest"], digest)
            decision = entry["decision"]
            self.assertEqual(decision["license"], "MIT")
            self.assertEqual(decision["replay"][:3], list(m.LANES.values()))
            self.assertEqual(decision["replay"][-1], record["claims"])
            self.assertFalse(decision["training"] or decision["release"])
            self.assertEqual(decision["uses"], ["source_lm" if k.startswith("source_") else "proof_supervision"])
