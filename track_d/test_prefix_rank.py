import unittest
from .prefix_report import expected,summarize


class TestPrefix(unittest.TestCase):
    def test_expectation(self):
        self.assertEqual(expected(0,0,8),0)
        self.assertEqual(expected(3,1,4),1)
        self.assertAlmostEqual(expected(8,2,2),1-15/28)

    def test_early(self):
        p=[range(8),range(8)]
        recs=[[(True,2),(True,4)]+[None]*6,[None,(False,2),(True,3)]+[None]*5]
        r,ev=summarize(p,recs,{0})
        self.assertEqual(ev,[{0},{0},{0,1},{0,1}])
        self.assertEqual(r[2],dict(k=4,total=2,extra=1,calls=4,early=3,seconds=7.))
