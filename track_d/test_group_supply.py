import unittest
from .group_supply import labels,slates,summarize
from .chars import Alphabet


class TestSupply(unittest.TestCase):
    def test_eligibility(self):
        status={'a':'verified','b':'timeout','c':'lean_error'}
        self.assertEqual(labels([None,'a','b','c'],status),dict(pos=['a'],neg=['c']))
        rec=dict(i=0,actions={'a':'simp [x]'},labels={'one':labels(['a'],status),'four':labels(['b','c'],status)})
        result=summarize([rec],[dict(goal='g',action='other')],Alphabet([]),set())
        self.assertEqual(result['either']['new'],0)
        self.assertEqual(result['either']['new_cross'],1)
        self.assertEqual(result['either']['different'],1)

    def test_prefix(self):
        s='theorem foo : True := by trivial\ntheorem bar : False := by\n  '
        r=dict(line=2,goal='⊢ bar')
        self.assertEqual(slates(r,s)['one'][0],'simp [foo]')
        self.assertEqual(slates(r,s),slates(r,s+'exact foo\nlemma xyz : True := by trivial'))
