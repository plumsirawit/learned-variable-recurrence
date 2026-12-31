import unittest
from .kernel_transitions import events


class TestTransitions(unittest.TestCase):
    def test_proofs_are_separate(self):
        self.assertFalse(events([])['verified'])
        a=('changed','timeout',False)
        b=('changed',['⊢ True'],False)
        c=('closed',None,True)
        self.assertFalse(events([a])['opened'])
        self.assertTrue(events([a,b])['unsolved_open'])
        self.assertFalse(events([b,c])['continued'])
        self.assertTrue(events([('changed',['⊢ True'],True)])['continued'])
