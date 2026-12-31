import unittest
import torch
from .subterm_pool import classify,fingerprint
from .subterm_overlap import windows


class Subterms(unittest.TestCase):
    def test_drift(self):
        self.assertNotEqual(fingerprint([1,2,3]),fingerprint([1,3,2]))
        self.assertEqual(classify('p✝ : P\n⊢ P','and.left h'),'review')
        self.assertEqual(classify('⊢ P','and.left h✝'),'printer')
        self.assertEqual(classify('⊢ ...','sorry'),'marker')
        self.assertEqual(classify('⊢ ⋯','x'),'printer')

    def test_offsets(self):
        x=torch.arange(512,dtype=torch.int16)
        a,b=windows(torch.stack([x,x.roll(3)])).reshape(2,-1)
        self.assertEqual(len(a),481)
        self.assertNotEqual(a[0],b[0])
        self.assertTrue((a[:-3]==b[3:]).all())
