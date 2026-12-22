import json
import unittest
from pathlib import Path
from . import alpha_export86 as export
from .digest_offer import encode, pin


class AlphaChecks(unittest.TestCase):
    def test_controls_and_targets(self):
        order = list(range(18))

        def read(rows):
            raw = b"".join(encode(row) + b"\n" for row in rows)
            return export.clean_trace(raw + b"COMPLETE\n", order)

        good = [[1, True, False], [3, True, False]] + [[1, False, False]] * 18
        self.assertEqual(len(read(good)), 18)
        for index, row in ((0, [1, False, False]), (3, [2, True, False]),
                           (2, [2, False, True]), (15, [0, False, False])):
            bad = good.copy()
            bad[index] = row
            with self.assertRaises(ValueError):
                read(bad)

    def test_grant_separation(self):
        root = Path(__file__).resolve().parents[1] / "reports/track_e"
        lineage = json.loads((root / "lineage.json").read_bytes())
        review = lineage["release_verification_86"]
        self.assertEqual(pin((root / "alpha85.json").read_bytes()), review["registry"])
        self.assertEqual(review["dependency_review"], pin(encode(review["verification"])))
        self.assertEqual(review["verification"]["lanes"], export.CHECKS)
        for key, h in review["roles"].items():
            entry = lineage[key]
            self.assertEqual(entry["manifest"], h)
            item = entry["decision"]
            self.assertFalse(item["training"] or item["release"] or item["teacher"])
            if key.endswith("definitions"):
                self.assertEqual(item["uses"], ["source_lm"])
                self.assertNotIn("proof_parent", item)
                self.assertEqual(item["packet"], export.v.PACKET)
                self.assertEqual(item["offer"], export.v.MANIFEST)
                self.assertEqual(item["rights"], export.v.GRANT)
                self.assertEqual(item["subset"], export.v.RETURN)
            else:
                self.assertEqual(item["verified"], 16)
                self.assertEqual(item["replay"][-1], review["dependency_review"])
