import json
from unittest import TestCase

from . import axel_build as b, axel_replay as replay, paired79
from .digest_offer import pin


class NativeTests(TestCase):
    def test_imports(self):
        roots = {"First", "Second"}
        self.assertEqual(
            b.imports("import Mathlib\nimport Second.X\nimport First.Y\n", roots),
            {"First/Y.lean", "Second/X.lean"},
        )
        for text in (
            "import Unknown\n",
            "import First..X\n",
            "import ..\n",
            "import /bad\n",
            "import Mathlib\nrun_cmd IO.println 1\n",
            "import Mathlib\naxiom a : True",
            "import Mathlib\n#eval 1",
            "import Mathlib\nunsafe def x := 1",
            "import Mathlib\nmacro_rules",
            "import Mathlib\nrun_meta f",
        ):
            self.assertIsNone(b.imports(text, roots))

    def test_transitive_owners(self):
        graph = {"A.lean": ["B.lean"], "B.lean": ["C.lean"], "C.lean": [], "D.lean": []}
        self.assertEqual(replay.closure("A.lean", graph), {"A.lean", "B.lean", "C.lean"})
        raw = b'IMPORTS ["A","B","C","Mathlib"]\nCOMPLETE\n'
        self.assertEqual(
            replay.owners(raw, {}, "A.lean", graph, graph)["native"],
            ["A.lean", "B.lean", "C.lean"],
        )
        for bad in (raw.replace(b'"C",', b""), raw.replace(b'"C",', b'"C","D",')):
            with self.assertRaises(ValueError):
                replay.owners(bad, {}, "A.lean", graph, graph)

    def test_scope(self):
        reports = b.e.REPORTS
        raw = (reports / "screening28.json").read_bytes()
        self.assertEqual(pin(raw), paired79.REGISTER)
        regs = json.loads(raw)
        self.assertEqual(set(regs), set(paired79.PREFLIGHT))
        self.assertEqual(sum(row[-1] for row in paired79.BATCHES), 620)
        for row in paired79.BATCHES:
            self.assertEqual(row[-1], regs[row[0]]["retained"])
            bad = row.copy()
            bad[-1] += 1
            with self.assertRaises(ValueError):
                paired79.scope(bad)
        wide = (reports / "deliveries79.json").read_bytes()
        self.assertEqual(pin(wide), b.e.DELIVERIES79)
        self.assertIn(b.e.WIDE[0], json.loads(wide)["deliveries"])

    def test_proof_lineage(self):
        from . import axel_review as review

        graph = json.loads((b.e.REPORTS / "lineage.json").read_bytes())
        record = graph["release_verification_79"]
        self.assertEqual(pin((b.e.REPORTS / "native79.json").read_bytes()), record["registry"])
        self.assertEqual(record["review"]["lanes"], review.LANES)
        for name, digest in record["roles"].items():
            entry = graph[name]
            self.assertEqual(entry["manifest"], digest)
            data = entry["decision"]
            self.assertEqual(data["license"], "MIT")
            self.assertIsNone(data["teacher"])
            self.assertEqual(data["uses"], ["source_lm" if name.startswith("source_") else "proof_supervision"])
            self.assertFalse(data["training"] or data["release"])
        self.assertTrue(review.covered(b"theorem x : True := by trivial"))
        for term in (b"no-AI", b"adapted from", b"CC-BY-NC", b"GPL", b"proprietary"):
            self.assertFalse(review.covered(term))
