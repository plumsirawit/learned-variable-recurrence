import unittest
from .depth_report import curve
from .cutoffs import FOUR,DEPTH,policy


class TestDepth(unittest.TestCase):
    def test_panels(self):
        self.assertEqual(policy('draw4'),(FOUR,16,244))
        self.assertEqual(policy('draw5'),(DEPTH,32,244))
        self.assertEqual(policy('draw8'),(DEPTH,32,244))
        self.assertEqual(policy('draw9'),(DEPTH,32,64))
        self.assertEqual(policy('draw32'),(DEPTH,32,64))
        with self.assertRaises(ValueError):
            policy('draw33')

    def test_exits(self):
        lengths=dict(a=2,b=3,c=4)
        data=curve([1,2],set(lengths),{'a'},{1:{'a','b'},2:{'b','c'}},{1:lengths,2:lengths})
        self.assertEqual(data[2]['tokens'],18)
        self.assertEqual(data[2]['symbolic_first'],14)
        self.assertEqual(data[2]['with_early_exit'],11)
        self.assertEqual(data[2]['extra'],2)
        self.assertEqual(data[2]['per_new'],4)
        with self.assertRaises(ValueError):
            curve([1],{'a','b','c','d'},{'a'},{1:{'b'}},{1:lengths})
