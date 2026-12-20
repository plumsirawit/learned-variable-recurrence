import unittest
import torch
from .label_control import COUNT,STEPS,ARMS,schedules


class SupervisionTest(unittest.TestCase):
    def test_prompt_assignment(self):
        ids=torch.zeros(STEPS,32,dtype=torch.long)
        ids[:,28:]=torch.tensor([COUNT,COUNT+1,COUNT,COUNT+2])
        mapping=torch.tensor([32,15,32])
        controls=schedules(29,ids,mapping)
        for arm in ARMS:
            self.assertTrue(torch.equal(controls[arm][:,:28],ids[:,:28]))
            self.assertTrue(torch.equal(controls[arm],schedules(29,ids,mapping)[arm]))
            self.assertLess(int(controls[arm].max()),COUNT)
        self.assertEqual(controls['uniform'][:,28:].unique().numel(),4*STEPS)
        self.assertTrue(torch.equal(controls['same'][:,28:],torch.tensor([[32,15,32,32]]).repeat(STEPS,1)))
        ids[0,30]=COUNT-1
        with self.assertRaises(ValueError):
            schedules(29,ids,mapping)
