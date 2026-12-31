import unittest
from .visible_names import contexts,insert,visible
from .chars import Alphabet


class TestVisible(unittest.TestCase):
    def test_names(self):
        a=Alphabet([])
        self.assertEqual(insert(a,'x'*384,['foo'],'d'),('',[]))
        self.assertEqual(insert(a,'x'*378,['foobar','foo','d','sorry'],'d'),('[foo]\n',['foo']))
        self.assertEqual(visible(a,'⊢'+'x'*383),'x'*383)

    def test_boundary(self):
        a=Alphabet([])
        m={'full':{'coef':[0]*18}}
        p='lemma pre : True := by trivial\ntheorem target : True := by\n  '
        ctx=contexts(a,'⊢ True','target',2,p,m)
        self.assertEqual(ctx,contexts(a,'⊢ True','target',2,p+'exact pre\nlemma extra : True := by trivial',m))
        self.assertEqual(ctx['mixed'],('[pre]\n',['pre']))
