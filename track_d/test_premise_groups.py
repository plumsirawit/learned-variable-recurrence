import unittest
from .premise_groups import exact,groups,proposals


class TestGroups(unittest.TestCase):
    def test_exact(self):
        names=['x','other','Foo.op','target','op']
        self.assertEqual(exact('other : x ⊢ Bar.op target',names),['Foo.op','target','op','x','other'])
        self.assertEqual(groups([],4),['']*8)
        self.assertEqual(groups(names,2),['simp [x, other]','simp [Foo.op, target]','simp [op]']+['']*5)
        self.assertEqual(groups(list(map(str,range(70))),4)[-1],'simp [28, 29, 30, 31]')
        with self.assertRaises(ValueError):
            groups(['dup','dup'],1)

    def test_future(self):
        r=dict(goal='⊢ n0 = n0',decl_line=11,decl='target')
        text=''.join(f'theorem n{i} : True := by trivial\n' for i in range(10))+'theorem target : True := by\n  '
        acts=proposals([(r,text)])
        self.assertEqual(acts,proposals([(r,text+'exact n1\nlemma later : True := by trivial')]))
        self.assertEqual(acts['near1']['0'][0],'simp [n9]')
        self.assertEqual(acts['all2']['0'][0],'simp [n0, n9]')
        self.assertTrue(all(len(v['0'])==8 for v in acts.values()))
