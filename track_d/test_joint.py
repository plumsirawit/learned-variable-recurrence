import unittest
import torch
from .train import PAD, SEP
from .disjoint import exclude
from .joint_audit import covered


class Joint(unittest.TestCase):
    def test_other_action_same_goal(self):
        a=torch.tensor([[[10,SEP,1,PAD]],[[10,SEP,2,3]],[[10,1,SEP,2]],[[1,SEP,2,PAD]]])
        kept,info=exclude(a,torch.tensor([[1,1]]))
        self.assertEqual(kept.tolist(),[2,3])
        self.assertEqual(info['available'],9)
        self.assertEqual(info['supervised_prompts'],1)

    def test_block_boundary(self):
        rows=torch.arange(4)
        lengths=torch.tensor([510,2,508,2])
        full,whole=covered(rows,lengths,torch.tensor([True,True]))
        self.assertEqual(full.tolist(),[0,1,2])
        self.assertEqual(whole.tolist(),[0,2])
        full,whole=covered(rows,lengths,torch.tensor([True,False]))
        self.assertEqual(full.tolist(),[0])
