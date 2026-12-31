from unittest import TestCase

from . import witness as w


class QueryTests(TestCase):
    def test_permutations_and_reversal(self):
        edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)]
        p = (3, 0, 2, 1)
        self.assertEqual(
            w.canonical(edges, 4),
            w.canonical([(p[v], p[u]) for u, v in edges], 4),
        )

    def test_redundant_source(self):
        # A length-four walk can be witnessed by alternating on a single pair.
        goal = [(0, 1), (1, 2), (2, 3), (3, 4)]
        source = [(0, 1), (1, 0), (1, 2), (2, 3)]
        self.assertFalse(w.covers(goal, source))

    def test_small_countermodels(self):
        from itertools import product

        key, (source, target, mapping) = next((k, d) for k, d in w.design() if d)
        self.assertEqual(w.image(target, mapping), source)
        for delete in source:
            smaller = set(source) - {delete}
            self.assertFalse(any(set(w.image(target, f)) <= smaller
                                 for f in product(w.VERTICES, repeat=5)))
        self.assertIn("rintro", w.render(key, (source, target, mapping))[1])
