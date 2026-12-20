import unittest
import torch
from .pair_control import fit,features,rank


class TestPairControl(unittest.TestCase):
    def test_order(self):
        fs=features('x : Foo ⊢ Bar.a = z',['simp [Foo]','simp [a]','simp [z]']+['']*5)
        self.assertEqual(len(fs[0]),12)
        self.assertEqual(fs[0][6],0)
        self.assertEqual(fs[0][9],1)
        self.assertEqual(rank(fs,[0]*6+[1]+[0]*5),[1,2,0,3,4,5,6,7])
        with self.assertRaises(ValueError):
            features('',['simp [a, b]'])

    def test_optimum(self):
        x=torch.tensor([[1.,0.],[-1.,0.],[0.,0.]],dtype=torch.double)
        w=torch.tensor([.6,.2,.2],dtype=torch.double)
        fit1=fit(x,w)
        self.assertGreater(fit1['coef'][0],1.)
        self.assertLess(fit1['grad'],1e-4)
        self.assertAlmostEqual(fit1['accuracy'],.7)
        self.assertEqual(fit1,fit(x,w))
