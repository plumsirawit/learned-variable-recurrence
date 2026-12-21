import unittest
from pathlib import Path
import tempfile
from .source_lm import project, digest, pin
from .selective import commitments
from .digest_offer import encode


class DenseOffer(unittest.TestCase):
    def setUp(self):
        self.e = dict(
            example_id="proof",
            input_lean="theorem q : True :=",
            target_lean=" by trivial",
            kind="proof",
            family_id="f",
            problem_id="x",
            proof_id="y",
            environment_id="z",
        )
        self.r = dict(example_id="proof", handle="h")
        self.a = dict(
            example_id="proof",
            result="valid",
            teacher="none",
            context_sha256="x",
            receipt_sha256=digest(self.r),
            original_sha256=pin(b"theorem q : True := by trivial"),
        )

    def test_view(self):
        e, a, r = project((self.e, self.a, self.r))
        self.assertEqual(e["input_lean"], self.e["input_lean"] + self.e["target_lean"])
        self.assertIsNone(e["target_lean"])
        self.assertEqual(a["receipt_sha256"], digest(r))
        self.assertEqual(a["permitted_use"], "source_lm")
        self.assertNotEqual(e["example_id"], self.e["example_id"])
        with self.assertRaises(ValueError):
            project((self.e, dict(self.a, result="failed"), self.r))
        with self.assertRaises(ValueError):
            project((self.e, self.a, dict(self.r, handle="unknown")))

    def test_selective(self):
        row = project((self.e, self.a, self.r))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "leaves"
            raw = encode([[row[0]["example_id"], *map(digest, row)]])
            p.write_bytes(raw)
            commitments(p, pin(raw), [row], 1)
            for rows in [[(row[0], dict(row[1], result="bad"), row[2])], [row, row]]:
                with self.assertRaises((KeyError, ValueError)):
                    commitments(p, pin(raw), rows, 1)
            with self.assertRaises(ValueError):
                commitments(p, "", [row], 1)

    def test_sparse_grant(self):
        row = project((self.e, self.a, self.r))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "rows"
            leaf = [row[0]["example_id"], *map(digest, row)]
            other = ["held", *map(digest, row)]
            raw = encode(sorted([other, leaf]))
            p.write_bytes(raw)
            commitments(p, pin(raw), [row], 2)
            with self.assertRaises(ValueError):
                commitments(p, pin(raw), [row], 1)
            for invalid in ([leaf, leaf], [other, leaf] if other > leaf else [leaf, other]):
                raw = encode(invalid)
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    commitments(p, pin(raw), [row], 2)

    def test_empty_and_unknown_selection(self):
        from .selective import selection

        for label in ("domaingroups", "nesta", "wideordera", "missing", "../unknown"):
            with self.assertRaises(ValueError):
                selection(Path("."), Path("."), label)
