import unittest
from .kernel_actions import actions


class TestActions(unittest.TestCase):
    def test_slates(self):
        models={'name':{'coef':[0]*8},'full':{'coef':[0]*18}}
        p='theorem foo : True := by trivial\nlemma bar : False := by\n  '
        r=dict(decl='bar',decl_line=2,goal='⊢ False')
        arms=actions(r,p,models)
        self.assertEqual(arms,actions(r,p+'exact foo\ntheorem later : True := by trivial',models))
        self.assertEqual(len(arms),8)
        self.assertEqual(arms['apply-full'],['apply foo']+['']*7)
        self.assertEqual(arms['simp-name'],['simp [foo]']+['']*7)
        with self.assertRaises(ValueError):
            actions(dict(r,decl_line=1),p,models)
