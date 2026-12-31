import unittest
from .action_support import propose
from .chars import Alphabet


class TestSupport(unittest.TestCase):
    def test_diagnostic(self):
        alpha=Alphabet([])
        row=dict(decl='foo',goal='y ' + 'a '*200 + ' x')
        s,stats=propose(alpha,row,'simp [x, y, x]')
        self.assertEqual((s['all'],s['visible'],s['absent']),('simp [x, y]','simp [x]','simp [y]'))
        self.assertTrue(stats['missing'] and stats['truncated'])
        self.assertFalse(any(propose(alpha,row,'simp [Test.foo]')[0].values()))
        s,_=propose(alpha,row,'simp ['+'x'*123+']')
        self.assertEqual(s['human'],'')
        self.assertTrue(s['long'])
