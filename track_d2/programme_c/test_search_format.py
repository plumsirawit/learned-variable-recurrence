import unittest

from .search_format import join_goals


class FormatTest(unittest.TestCase):
    def test_case_order(self):
        a, b = "case left\nn : ℕ\n⊢ n = n", "case right\n⊢ True"
        self.assertEqual(join_goals([a]), a)
        self.assertEqual(join_goals((b, a)), b + "\n" + a)

    def test_non_states(self):
        for value in ([], "⊢ True", ["⊢ True\n\n⊢ True"], ["⊢ True -- x"],
                      ["⊢ True", "unsolved goals"], ["⊢ True\n⊢ True"]):
            with self.assertRaises(ValueError):
                join_goals(value)
