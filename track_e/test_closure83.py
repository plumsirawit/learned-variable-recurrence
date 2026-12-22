import json
from pathlib import Path
import unittest

from . import closure83 as c
from .digest_offer import pin, encode


class ClosureTests(unittest.TestCase):
    def test_disjoint_supplement(self):
        g = json.loads((c.v.paired79.e.REPORTS / "lineage.json").read_bytes())
        node = g["release_verification_83"]
        self.assertEqual(pin(encode(node["review"])), node["claims"])
        self.assertEqual(node["review"]["lanes"], c.LANES)
        self.assertEqual(node["review"]["harness"], pin(Path(c.__file__).with_name("Closure437.lean").read_bytes()))
        self.assertEqual(node["review"]["sources"], c.SOURCES)
        for role in ("proof_", "source_"):
            prev = g[role + c.PARENT]["decision"]
            cur = g[role + c.ALIAS]["decision"]
            self.assertEqual(cur["inventory"], {"admitted": prev["inventory"]["source_review"]})
            self.assertEqual(cur["replay"], prev["replay"] + list(c.LANES.values()) + [node["claims"]])
            for key in ("batch", "subset", "rights", "producer", "teacher", "offer", "rows", "parser"):
                self.assertEqual(prev[key], cur[key])
            self.assertFalse(cur["training"] or cur["release"])
