import unittest
import torch
from .kernel_plan import repeat_first
from .kernel_pool import screening


class KernelTests(unittest.TestCase):
    def test_nested(self):
        g=torch.Generator().manual_seed(101)
        a=repeat_first(torch.arange(10),23,g)
        self.assertTrue(a[:10].equal(torch.arange(10)))
        self.assertEqual(len(a),23)
        self.assertEqual(set(a[10:20].tolist()),set(range(10)))
        with self.assertRaises(ValueError):
            repeat_first(torch.zeros(4),7,g)

    def test_filter(self):
        def result(title,body,near=False):
            return screening(title,'theorem '+title+' : True := '+body,lambda s:near,{'held'})[0]
        self.assertEqual(result('A.b','True.intro'),'keep')
        self.assertEqual(result('A.held','True.intro'),'overlap')
        self.assertEqual(result('A.b','True.intro',True),'overlap')
        self.assertEqual(result('A.b','sorryAx'),'markers')
        self.assertEqual(result('A.b','x✝'),'markers')
