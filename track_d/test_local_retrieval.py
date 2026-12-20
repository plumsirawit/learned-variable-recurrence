import unittest
from .local_retrieval import propose


class TestLocal(unittest.TestCase):
    def test_order_and_cut(self):
        r=dict(goal='⊢ Foo = Foo',decl_line=3,decl='testName')
        text='theorem good : Foo = Foo := by rfl\nlemma near : Bar := proof\ntheorem testName : Foo = Foo := by\n  '
        s,keys=propose(r,text,0)
        self.assertEqual(keys,['near','good'])
        self.assertEqual(s['ranked'][0],'simp [good]')
        self.assertEqual(s['recent'][0],'simp [near]')
        self.assertTrue(all(len(z)==8 for z in s.values()))
        self.assertEqual((s,keys),propose(r,text+'exact good\nlemma more : Foo = Foo := by rfl',0))
        with self.assertRaises(ValueError):
            propose(dict(r,decl_line=2),text,0)
