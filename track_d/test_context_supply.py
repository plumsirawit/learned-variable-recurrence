import unittest
import torch
from .chars import Alphabet
from .context_supply import schedule,paired


class TestContextSupply(unittest.TestCase):
    def test_schedule(self):
        sets=[[34,35],[36]]
        x=schedule(29,34,sets,3)
        self.assertTrue(torch.equal(x,schedule(29,34,sets,3)))
        self.assertTrue((x[:,:28]<34).all())
        self.assertTrue((x[:,28:]>=34).all())
        self.assertEqual(int((x==36).sum()),6)

    def test_labels(self):
        a=Alphabet([])
        x,y=paired(a,'⊢ x','apply rule','[rule]\n')
        self.assertEqual(x[0],y[0][7:])
        with self.assertRaises(ValueError):
            paired(a,'z'*384,'rfl','[rule]\n')
