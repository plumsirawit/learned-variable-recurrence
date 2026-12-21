import unittest
import numpy as np

from . import data_recovery as d


class Coverage(unittest.TestCase):
    def test_full_and_partial(self):
        for n in [1, 8192, 23795, d.BLOCK, d.BLOCK + 17]:
            a = np.arange(n + 1, dtype=np.uint16)
            pairs = []
            for step in range((n + d.BLOCK - 1) // d.BLOCK):
                for rank in range(d.WORLD):
                    for first, size, x, y, total in d.dense(a, step, rank, 8187):
                        self.assertEqual(total, min(d.BLOCK, n - step * d.BLOCK))
                        self.assertEqual(x.shape, y.shape)
                        self.assertEqual(list(x.shape), [4, 2048])
                        np.testing.assert_array_equal(
                            x.flatten()[:size].numpy(), a[first : first + size]
                        )
                        np.testing.assert_array_equal(
                            y.flatten()[:size].numpy(), a[first + 1 : first + size + 1]
                        )
                        self.assertTrue((x.flatten()[size:] == 8187).all())
                        self.assertTrue((y.flatten()[size:] == -100).all())
                        pairs.extend(range(first, first + size))
            self.assertEqual(sorted(pairs), list(range(n)))

    def test_cursors(self):
        spec = dict(dense=[8, 4], sft=[22, 31], order="a", rights="b")
        for i in range(1, 5):
            state = d.receipt(spec, i, [[r] * i for r in range(3)])
            self.assertEqual(d.negative(state, spec), 9)
            self.assertEqual(d.restore(state, d.stamp(state), spec, i, 2), d.stamp([2] * i))
        self.assertEqual(d.cursor(spec, 3), dict(completed=3, dense=12, supervised=1, labels=22))
        for bad in [-1, 5, True, 1.0]:
            with self.assertRaises(ValueError):
                d.cursor(spec, bad)
        with self.assertRaises(ValueError):
            d.receipt(spec, 1, [[1], [2], []])

    def test_corruption(self):
        spec = dict(dense=[6], sft=[])
        hist = [[dict(step=0, rank=k, targets=2, total=6, spans=[[k * 2, 2]])] for k in range(3)]
        d.compare(spec, hist)
        for bad in [dict(total=2), dict(targets=3), dict(rank=0), dict(spans=[[0, 2]])]:
            with self.assertRaises(ValueError):
                d.compare(spec, [*hist[:2], [dict(hist[-1][0], **bad)]])
