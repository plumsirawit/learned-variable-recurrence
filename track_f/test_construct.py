import unittest
from unittest.mock import patch
from . import construct as c, compact, repair


class GenerationTests(unittest.TestCase):
    def test_unlabelled_shapes(self):
        for n, count in enumerate([1, 1, 2, 5, 14, 42]):
            self.assertEqual(len(set(c.forest(n))), count)
        keys = list(c.diagrams(4))
        self.assertEqual(len(set(keys)), 32)
        self.assertTrue(all(a <= b for _, a, b in map(lambda k: k.split("/"), keys)))

    def test_reserve_before_render(self):
        keys = list(c.diagrams(4)) + list(c.folds(3))
        reserved = [k for k in keys if c.split(k) == "reserve"]
        self.assertEqual(len(reserved), 14)
        with patch.object(c, "adjoint") as adj, patch.object(c, "fold") as fold:
            for k in reserved:
                with self.assertRaises(ValueError):
                    c.render(k)
            adj.assert_not_called()
            fold.assert_not_called()

    def test_contraction(self):
        for n in range(2, 6):
            for tree in c.forest(n):
                for upper in (False, True):
                    word = c.boundary(tree, upper, iter(range(n)))
                    edges = list(c.contract(word, upper))
                    self.assertEqual(len(edges), n)
                    for src, dst, k in edges:
                        small, big = sorted((src, dst), key=len)
                        self.assertEqual(big[:k] + big[k + 2 :], small)
                        self.assertEqual(big[k][1], big[k + 1][1])

    def test_no_cosmetic_repeats(self):
        rows = [
            (k, c.render(k)) for k in [*c.diagrams(4), *c.folds(3)] if c.split(k) == "train"
        ]
        self.assertEqual(len({head for _, (head, _) in rows}), 34)
        self.assertEqual(len({compact.shorten(k, p) for k, (_, p) in rows}), 34)

    def test_grammar(self):
        head = "(i0 : ι) : r x (g i0 x) :="

        def cut(prop):
            return repair.suggestion(head, f"have h : r {prop} := discarded")

        self.assertEqual(
            cut("(f i0 x) x"), " by\n  have aux : r (f i0 x) x := by grind\n  grind"
        )
        for bad in (
            "x x",
            "(f i9 x) x",
            "x (g i0 x)",
            "x (f i0 x) x",
            "(f i0 x x",
            "x #eval",
            "x sorry",
            "x /- hi -/",
        ):
            self.assertIsNone(cut(bad))
