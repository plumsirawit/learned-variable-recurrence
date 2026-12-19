import unittest
import torch
from .terminal_fit import schedules


class TestPairs(unittest.TestCase):
    def test_coupling(self):
        m=list(range(20))
        v=list(range(20,40))
        draws=schedules(50,m,v,17)
        for tag in ('A','M','V'):
            self.assertEqual(draws[tag].shape,(2000,32))
            self.assertTrue(torch.equal(draws['A'][:,:24],draws[tag][:,:24]))
        self.assertTrue(torch.equal(draws['M'][:,24:]+20,draws['V'][:,24:]))
        self.assertFalse(torch.equal(draws['A'],schedules(50,m,v,29)['A']))
        self.assertTrue(torch.equal(draws['V'],schedules(50,m,v,17)['V']))
