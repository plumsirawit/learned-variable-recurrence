"""Local invariants without access to private examples, GPUs or the network."""

import unittest

import numpy as np
import torch

from .bpe import evidence
from .budget import projection
from .frontier import split
from .intake import select
from .f2_bpe import RESERVED
from .rehearse import batches, cursor, rate
from .replay import accepted, prefix
from .schedule import groups
from .views import simple_header


class Ready(unittest.TestCase):
    def test_proof_boundaries(self):
        self.assertTrue(simple_header("theorem p (x : Nat) : x = x :="))
        for header in ["lemma a (x : Nat :=", "lemma a : T where field :=", "lemma a : let x :="]:
            self.assertFalse(simple_header(header))
        r = dict(head="lemma p : True :=", body=" by trivial", name="p", line=2, id="c" * 64)
        source, name = prefix(
            ["import Init\n", "lemma p : True := by trivial"], r, "trivial", True, True
        )
        self.assertIn("lemma " + name + " : True := by trivial", source)
        self.assertNotIn("lemma p :", source)
        with self.assertRaises(ValueError):
            prefix([], r, "trivial\n#eval 1")

    def test_axioms(self):
        self.assertTrue(accepted("'X.z' depends on axioms: [propext, Classical.choice]", "z"))
        for msg in [
            "'x' depends on axioms: [sorryAx]",
            "'x' depends on axioms: [foo]",
            "'y' does not depend on any axioms",
            "'x' does not depend on any axioms\n" * 2,
        ]:
            self.assertFalse(accepted(msg, "x"))

    def test_sources(self):
        self.assertEqual(split("Mathlib/A/x.lean"), split("Mathlib/A/y.lean"))
        self.assertIsNone(select("mirror-afp-devel", "thys/Foo/x.thy", {"Foo": "lgpl"}))
        self.assertIsNone(select("stan-dev_math", "lib/thing.hpp", {}))
        self.assertIsNone(select("mpmath_mpmath", "mpmath/tests/test_x.py", {}))
        self.assertEqual(select("mpmath_mpmath", "mpmath/libmp/libelefun.py", {}), "code")

    def test_global_denominator(self):
        codes = dict(zip(RESERVED, range(8184, 8192)))
        BOS, EOS, RESPONSE = codes["action"], codes["eos"], codes["response"]
        labels = []
        block = []
        for i in range(8):
            row = [BOS, 2, RESPONSE] + [4] * (i + 1) + [EOS]
            block.append((i, len(labels), len(row) - 1, i + 2, 0))
            labels.extend(row)
        count = 0
        for rank in range(3):
            for x, y, n in batches(40, rank, "cpu", None, np.array(labels), [block], codes):
                self.assertEqual(n, 44)
                self.assertTrue(torch.all(y[:, :2] == -100))
                count += int((y != -100).sum())
        self.assertEqual(count, n)
        self.assertEqual(cursor(41, [block])["labels"], n)
        self.assertEqual(cursor(40, [block])["labels"], 0)
        self.assertAlmostEqual(rate(39, 40, 2, 3e-4), 3e-5)

    def test_schedule(self):
        items = [(i, 0, i + 2, 1, 0) for i in range(193)]
        a = groups(items)
        self.assertEqual(a, groups(items[::-1]))
        self.assertEqual(sorted(row for b in a for row in b), items)
        self.assertTrue(all(3 <= len(b) <= 96 for b in a))

    def test_cap_and_exposure(self):
        cost = projection()
        self.assertEqual(cost["parameters"], 125854464)
        self.assertLessEqual(cost["measured_parameters"], 50000000)
        mix = evidence("mix")
        verified = evidence("validate")
        self.assertEqual(
            verified["unique_content"] + verified["repeated_content"] + mix["predictions"]["eos"] - 1,
            cost["dense"],
        )
        self.assertEqual(sum(verified["smoke"].values()), 40 * 98304)
        self.assertEqual(evidence("bpe")["repeat"], evidence("bpe")["sha"])
        self.assertEqual(
            sum(v["rows"] for v in evidence("supervised")["kinds"].values()), verified["supervised_rows"]
        )
        self.assertTrue(evidence("checkpoint")["matched"])


if __name__ == "__main__":
    unittest.main()
