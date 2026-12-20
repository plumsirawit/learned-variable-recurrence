import unittest
from .local_budgets import serial,positions


class TestBudgets(unittest.TestCase):
    def test_early(self):
        seq=[(4,False),(3,True),(2,False)]
        self.assertEqual(serial(seq,6),(6,False))
        self.assertEqual(serial(seq,7),(7,True))
        self.assertEqual(serial(seq,10),(7,True))
        self.assertEqual(serial(seq[:1],8),(4,False))

    def test_padding(self):
        self.assertEqual(positions([[1],[1,2]],[dict(tokens=5),dict(tokens=3)]),12)
        with self.assertRaises(ValueError):
            positions([[1]],[])
