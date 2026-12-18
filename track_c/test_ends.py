import unittest
import random

import numpy as np

from lvr.bench_v2d2 import moves, bfs
from track_c.ends import DIM, ARMS, dense, encode, measure, examples, fit


class TestEnds(unittest.TestCase):
    def test_labels(self):
        for u,t,dist in examples(random.Random(123), 10, [(8, 2)], set()):
            self.assertEqual(dist[u], 2)
            self.assertEqual(bfs(u, 2)[t], 2)
            self.assertTrue(any(dist.get(v) == 1 for _,v in moves(u)))
            for a,v in moves(u):
                self.assertIn((a,u), moves(v))
                x = dense(np.array([encode(u,t,a)]))
                self.assertEqual(x.shape, (1,DIM))
                self.assertEqual(x.sum(),10)

    def test_one_move(self):
        x = np.array([encode((1,2,1),(2,1,2),1)])
        weights = fit(101, 32, x, np.ones(1, "f"))
        data = measure([((1,2,1),(2,1,2))], 1, weights, 101)
        for arm in ARMS:
            self.assertEqual(data["outcomes"][arm][0][0], 1)

    def test_different_states(self):
        cases = [(u,t) for u,t,_ in examples(random.Random(101),10,[(8,3)],set())]
        x = np.array([encode(*cases[0],moves(cases[0][0])[0][0])])
        weights = fit(101, 32, x, np.ones(1, "f"))
        a = measure(cases, 3, weights, 101)["outcomes"]
        self.assertEqual(a, measure(cases, 3, weights, 101)["outcomes"])
        self.assertEqual([max(x[0],y[0]) for x,y in zip(a["left"],a["right"])],
                         [v[0] for v in a["union"]])


if __name__ == "__main__":
    unittest.main()
