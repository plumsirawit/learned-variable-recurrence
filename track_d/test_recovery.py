import unittest
from unittest.mock import Mock
import torch
from .recovery import Cut,compare


class TestRecovery(unittest.TestCase):
    def test_guard_precedes_injection(self):
        guard=Mock(failed=False)
        guard.stop.side_effect=[False,True]
        g=Cut(guard,2)
        self.assertFalse(g.stop())
        self.assertTrue(g.stop())
        self.assertFalse(g.planned)
        guard.stop.side_effect=[False,False]
        g=Cut(guard,2)
        self.assertFalse(g.stop())
        self.assertTrue(g.stop())
        self.assertTrue(g.planned)

    def test_compare(self):
        t=torch.tensor([1.,2.])
        a=dict(state=[(t,3)])
        self.assertEqual(compare(a,a)['different'],0)
        self.assertEqual(compare(a,dict(state=[(t+1,3)]))['max_abs'],1)
        with self.assertRaises(ValueError):
            compare(a,dict(state=[(t,4)]))
