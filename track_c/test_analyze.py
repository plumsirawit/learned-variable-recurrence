import unittest
from analyze import Index, actions, evaluate, heldout, interval, order, replay, load
from tempfile import NamedTemporaryFile


def example(**kwargs):
    miss = ["error", 1, 10]
    hit = ["ok", 3, 30]
    return dict(module="toy", x=["t:Eq"], p=["partial", 2, 20], f=["t:True"],
                k=[hit] + [miss]*6, r=[miss, hit] + [miss]*5) | kwargs


class TestPolicy(unittest.TestCase):
    def test_split(self):
        self.assertFalse(heldout("Init.Data.Nat.Div.Basic"))
        self.assertTrue(heldout("Init.Data.Nat.Basic"))

    def test_menu(self):
        self.assertEqual(order([3, 3, 4], True), [0, 2, 1])
        self.assertEqual(order([3, 3, 4]), [0, 1, 2])
        r = example()
        self.assertEqual(replay(r, "K", [0, 1], 1), (1, 2, 5, 50))
        self.assertEqual(replay(r, "N", [0, 1], 1), (1, 2, 4, 40))
        self.assertEqual(replay(r, "R", [0, 1], 1), (0, 2, 3, 30))
        self.assertEqual(replay(example(p=["ok", 1, 2]), "K", [0], 1), (1, 1, 1, 2))
        self.assertEqual(actions(example(k=None), "K"), r["r"])
        self.assertEqual(actions(r, "J"), r["k"] + r["r"])

    def test_neighbours(self):
        db = Index([{"a", "b"}, {"a"}, {"a"}, {"x"}])
        self.assertEqual(db.nearest({"a"}), [1, 2, 0, 3])
        self.assertEqual(interval(["a", "a", "b"], [0, 0, 0]), [0, 0, 0])

    def test_synthetic(self):
        result = evaluate([example()], [example(), example(p=["ok", 5, 6], k=None)])
        self.assertEqual(result["arms"]["K-F/1"][:2], [2, 3])
        self.assertEqual(result["arms"]["R-X/1"][:2], [2, 3])

    def test_no_partial(self):
        with NamedTemporaryFile() as f:
            with self.assertRaises(ValueError):
                load(f.name)


if __name__ == "__main__":
    unittest.main()
