import unittest
from . import branching as b


class BranchTest(unittest.TestCase):
    def test_split_before_render(self):
        self.assertEqual(len(b.design()), 10)
        self.assertEqual(list(b.design().values()).count("reserve"), 3)
        heads = set()
        for key, role in b.design().items():
            if role == "reserve":
                with self.assertRaises(ValueError):
                    b.render(key)
                continue
            head, proof = b.render(key)
            self.assertTrue(head.endswith(":="))
            self.assertTrue(proof.startswith(" by"))
            self.assertFalse(any(t in b.CONTEXT + head + proof for t in
                                 ('#', '"', '--', '/-', 'sorry', 'admit', 'unsafe')))
            heads.add(head)
        self.assertEqual(len(heads), 7)
