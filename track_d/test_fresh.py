import unittest
from .fresh_verify import summarize


class FreshTest(unittest.TestCase):
    def test_collapsed_actions(self):
        task=dict(action='simp',file='m')
        tasks={'a':(task,'','rfl'),'b':(task,'','rfl')}
        loss=('','excluded')
        win=('exact h','verified')
        d={'a':[loss]+[win]*7,'b':[win]+[loss]*7}
        z=summarize(tasks,d)
        self.assertEqual([z[k] for k in ('successful','greedy','extra','strings','pairs','files')],[2,1,1,1,2,1])
        self.assertEqual(z['frequency'][7],1)
        self.assertEqual(z['unique'][1],2)
        self.assertFalse(z['eligible'])
        d['a'][1]=('simp','verified')
        with self.assertRaises(ValueError):
            summarize(tasks,d)
