import unittest

from formalmath_compare import compare, cross_tab


class TestComparison(unittest.TestCase):
    def test_first_cohort(self):
        self.assertEqual(cross_tab(32382, 31624, 3520, 3499),
                         dict(both=3499, screen_only=28125, references_only=21, neither=737))
        with self.assertRaises(ValueError):
            cross_tab(10, 8, 8, 2)

    def test_non_nested_unknowns_and_overlap(self):
        result = compare([
            ("a", (True, True, True, False), ["origin", "origin", "notice"]),
            ("b", (True, True, True, False), ["notice"]),
            ("c", (True, True, None, False), None),
            ("d", (False, True, True, True), []),
            ("e", (True, True, True, None), None),
            ("f", (True, True, True, False), None),
        ], expected=6)
        self.assertEqual(result["views"][2], {"1": 5, "0": 0, "?": 1})
        self.assertEqual(result["patterns"]["0111"], 1)
        losses = result["c_outside_d"]
        self.assertEqual(losses["gross"], {"origin": 1, "notice": 2})
        self.assertEqual(losses["sole"], {"notice": 1})
        self.assertEqual(losses["overlap"], [["notice", "origin", 1]])
        self.assertEqual(losses["incomplete"], 2)

    def test_reject_bad_union(self):
        row = ("a", (False, True, None, False), None)
        for rows in [[row, row], [row], [("a", (1, True, True, True), None)]]:
            with self.assertRaises(ValueError):
                compare(rows, expected=2)


if __name__ == "__main__":
    unittest.main()
