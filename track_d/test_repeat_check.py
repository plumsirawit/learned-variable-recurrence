import unittest
from .repeat_check import cap


class TestCap(unittest.TestCase):
    def test_sparse(self):
        p={0:[None,('a',1),('a',1),None,('b',2),('c',3),None,None],1:[]}
        self.assertEqual(cap(p,2),{0:[('a',1),('b',2)],1:[]})
        self.assertEqual(len(cap(p,4)[0]),3)
        with self.assertRaises(ValueError):
            cap(p,3)
