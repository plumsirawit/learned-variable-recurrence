import unittest
from .tau_screen import extract


class TestTau(unittest.TestCase):
    def test_namespace(self):
        s="""module
public section
/- lemma ignored : True := trivial /- nested -/ -/
namespace One.Two
section Foo
@[simp] theorem a (h : True) : True := h
end Foo
end One.Two
theorem b : True := trivial
"""
        self.assertEqual(extract(s),{'One.Two.a':'(h : True) : True','b':': True'})

    def test_reject(self):
        for t in ['private theorem a : True := trivial','theorem a (x : Nat := 0) : True := trivial',
                  'namespace Bad\ntheorem x : True := trivial\nend Other','theorem x : True := trivial /-']:
            self.assertIsInstance(extract(t),str)
