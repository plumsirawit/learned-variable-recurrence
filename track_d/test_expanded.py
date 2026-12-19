import unittest
from itertools import product
from .expanded import safe_prefix


class Bounds(unittest.TestCase):
    def test_all_small_subsets(self):
        # 0 impossible, 1 sparse but excluded, 2 true candidate.
        for tags in product(range(3),repeat=7):
            calls=[]
            def maybe(i):
                calls.append(i)
                return tags[i]>0
            inspected=[i for i,n in safe_prefix(range(len(tags)),maybe,3)]
            self.assertEqual(inspected,calls)
            reserved=[i for i,t in enumerate(tags) if t==2][3:]
            self.assertFalse(set(reserved)&set(calls))
