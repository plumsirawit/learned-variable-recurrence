"""Synthetic handoff regressions. No Lean or private input required."""

import json
from pathlib import Path
import tempfile
import unittest
from . import equivalence as eq


class HandoffTest(unittest.TestCase):
    def test_bound_inputs_and_results(self):
        receipt = json.loads(
            (
                Path(__file__).resolve().parents[2]
                / "reports/track_d2/programme_c/equivalence_check1.json"
            ).read_bytes()
        )
        for k, obj in (
            ("requests", eq.inputs()),
            ("outcomes", eq.evidence(eq.EXPECTED)),
        ):
            self.assertEqual(eq.sha256(eq.canonical(obj)).hexdigest(), receipt[k])
        self.assertEqual(
            receipt["implementation"],
            eq.sha256(Path(eq.__file__).read_bytes()).hexdigest(),
        )

    def test_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "result"
            expected = eq.evidence(eq.EXPECTED)
            p.write_bytes(eq.canonical(expected))
            self.assertIn("9 synthetic", eq.compare(p))
            for k, v in (
                ("split", "train"),
                ("grants", False),
                ("pairs", []),
                ("result", "match"),
                ("disposition", "match"),
            ):
                doc = eq.evidence(eq.EXPECTED)
                doc["cases"][1][k] = v
                p.write_bytes(eq.canonical(doc))
                with self.assertRaises(ValueError):
                    eq.compare(p)
            p.write_bytes(b'{"cases":[],' + eq.canonical(expected)[1:])
            with self.assertRaises(ValueError):
                eq.compare(p)
