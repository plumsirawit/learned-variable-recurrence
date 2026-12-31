import unittest
from .kernel_selector import candidates,vector,pairs,ordering


class TestSelector(unittest.TestCase):
    def test_headers(self):
        src='lemma foox : Foo := by trivial\nprivate theorem bar : Bar := by trivial\nlemma bar : Baz := by trivial\n'
        entries=list(candidates(src))
        self.assertEqual(entries,[('bar',3,': Baz'),('foox',1,': Foo')])
        x=[vector('⊢ Foo',entry,i) for i,entry in enumerate(entries)]
        self.assertEqual(len(x[0]),18)
        self.assertEqual(ordering(x,'overlap',{}),[1,0])

    def test_weights(self):
        d=[('a',1,[[1],[2]],[False,True]),('b',1,[[0],[4],[1]],[False,True,False])]
        x,w=pairs(d)
        self.assertEqual(x.tolist(),[[1],[4],[3]])
        self.assertEqual(w.tolist(),[.5,.25,.25])
