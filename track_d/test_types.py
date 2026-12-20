import unittest
from .chars import Alphabet
from .type_context import make
from .oracle_names import intervention


class Types(unittest.TestCase):
    def test_match(self):
        a=Alphabet([])
        got=intervention(a,'⊢ A','apply foo','target',['bar','abcd','foo'])
        self.assertEqual(got,dict(oracle='[foo]\n',decoy='[bar]\n'))
        self.assertFalse(intervention(a,'⊢ foo','apply foo','target',['bar','foo']))

    def test_header(self):
        a=Alphabet([])
        p='theorem aa (n : Nat) : n = n := by rfl\ntheorem later : False := by\n'
        (u,v),mode=make(a,'⊢ True','[aa later]\n',p,2)
        self.assertEqual(mode,1)
        self.assertEqual(len(a.encode(u)),len(a.encode(v)))
        self.assertNotIn('later',v)
        self.assertNotIn('rfl',v)
        self.assertIn('n = n',v)
        self.assertNotIn('n = n',u)

    def test_multibyte(self):
        a=Alphabet([])
        p='theorem aa : '+'α'*120+' := by rfl\n'
        (u,v),mode=make(a,'⊢ True','[aa]\n',p,2)
        self.assertEqual(mode,2)
        self.assertEqual(len(a.encode(u)),len(a.encode(v)))
        self.assertLessEqual(len(a.encode(v)),128)
