"""No training or access to private or evaluation data."""

import json
import unittest
from .arms import layout, ARMS, ROWS, WIDTH
from .bpe import E, evidence
from .candidates import header, unpack
from .canonical import restricted


class TestReview(unittest.TestCase):
    def test_arm_substitutions(self):
        review = evidence("review")
        logs = evidence("matched")
        arms = {k: layout(v) for k, v in ARMS.items()}
        for key, seq in arms.items():
            self.assertEqual(len(seq), len({(s, i) for _, s, i in seq}))
            self.assertEqual(len(seq) * WIDTH, 98304 * 1000)
            self.assertEqual(len(seq) * WIDTH, sum(logs["arms"][key]["counts"].values()))
        for pair, slots in [("AB", 36), ("BC", 20), ("AC", 56)]:
            a, b = pair
            count = sum(x != y for x, y in zip(arms[a], arms[b], strict=True))
            self.assertEqual(count, slots * ROWS)
            self.assertEqual(count, review["different_rows"][pair])

    def test_safe_reconstruction(self):
        self.assertTrue(restricted("(x : ℝ) : x = x", "by rfl"))
        for term, proof in [
            ("(x : ℝ) : True -- bad", "by simp"),
            (": True", "by sorry"),
            (": True", "by rfl\n#eval 0"),
            (": a = a", "by rfl; skip"),
            (": a ^ 555 = a", "by simp"),
        ]:
            self.assertFalse(restricted(term, proof))

    def test_candidate_fields(self):
        h = "theorem a (x : ℕ) : x = x := by sorry"
        self.assertIsNotNone(header(h))
        self.assertIsNone(header(h + "\ntheorem b : True := by sorry"))
        self.assertIsNone(header("theorem a (x : Nat := 0) : x = x := by sorry"))
        self.assertEqual(2, len(unpack("Lean-Workbook", dict(formal_statement=h, proof=["a", "b"]))[1]))

    def test_status_and_cost(self):
        roles = evidence("lineage")
        for r in map(json.loads, (E / "canonical.jsonl").read_text().splitlines()):
            self.assertEqual(r["proofs"], sum(r["status"].values()))
            c = roles[r["file"]]
            self.assertEqual(
                r["screened"]["body"], sum(n for k, n in c.items() if k.endswith("_tokens"))
            )
            self.assertEqual(
                r["screened"]["labels"], sum(n for k, n in c.items() if not k.endswith("_tokens"))
            )
        self.assertEqual(
            sum(x["twice"] for x in evidence("ports")["counts"].values() if "twice" in x), 64
        )


if __name__ == "__main__":
    unittest.main()
