from collections import Counter
from unittest import TestCase

from .full_tree import trace_file


class TracePositions(TestCase):
    def count(self, source, tactic="rfl", col=2, goals="⊢ 1 = 1", errors=0):
        row = dict(file="fixture", tactic=tactic, goals=goals, line=1, col=col,
                   decl="a", decl_line=1)
        pairs, counts, parents = [], Counter(), set()
        trace_file(dict(file="fixture", errors=errors, tactics=[row, row]),
                   source, counts, pairs, parents)
        return counts, pairs, parents

    def test_character_position_and_repeats(self):
        counts, pairs, parents = self.count("α rfl")
        self.assertEqual(len(pairs), 2)
        self.assertEqual(len(parents), 1)
        self.assertEqual(self.count("α rfl", col=3)[0]["position_hold"], 2)
        self.assertEqual(self.count("  exact rfl")[1], [])

    def test_exclusions(self):
        self.assertFalse(self.count("  rfl", errors=1)[1])
        self.assertFalse(self.count("  rfl", goals="diagnostic: explanation")[1])
        self.assertFalse(self.count("  rfl", tactic="rfl"+" "*190)[1])
        a = "rfl -- note"
        self.assertEqual(self.count("  "+a, tactic=a)[1][0][1], "rfl")
