import json
from pathlib import Path
import unittest

from . import accumulator as a


class AccumulatorTest(unittest.TestCase):
    def test_split_and_comparators(self):
        for key, role in a.design().items():
            if role == "reserve":
                with self.assertRaises(ValueError):
                    a.render(key)
                continue
            context, head, proofs = a.render(key)
            self.assertEqual(set(proofs), {"reference", *a.CONTROLS})
            self.assertNotIn("∀", head)
            self.assertEqual(proofs["reference"].split(" generalizing a")[0],
                             proofs["supplied_invariant"].split(" generalizing a")[0])
            for tag, proof in proofs.items():
                self.assertEqual("have aux" in proof, tag in ("reference", "supplied_invariant"))
                self.assertFalse(any(t in context + head + proof for t in
                                     ("#", '"', "--", "/-", "sorry", "admit", "unsafe")))

    def test_pinned_receipt(self):
        root = Path(__file__).resolve().parents[1] / "reports/track_f"
        doc = json.loads((root / "accumulator.json").read_bytes())
        report = doc["summary"]
        self.assertEqual(a.p.pin(a.p.encode(report)), doc["receipt"])
        self.assertEqual(report["generator"], a.p.sha(Path(a.__file__)))
        self.assertFalse(report["uses"] or report["admitted"] or report["training"])
