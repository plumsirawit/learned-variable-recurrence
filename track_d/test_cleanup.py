import unittest
from .cleanup import allowed,verify
from .control import start


class TestCleanup(unittest.TestCase):
    def test_syntax(self):
        for a in ('rintro x hx','rw [← Nat.add_comm x y] at h','ext','skip','refine f ?_',
                  'simp only [h, *]','apply @id','simpa using f a b'):
            self.assertTrue(allowed(a,'demo'),a)
        for a in ('sorry','native_decide','simp; done','unfold sorryAx','rw [h]\nrun_tac',
                  'apply by','intro h\n#eval 1','exact demo','refine f (by sorry)','rw [h, admit]'):
            self.assertFalse(allowed(a,'demo'),a)

    def test_finish(self):
        start()
        prefix='import Mathlib\ntheorem trackD (x : Nat) : x + 0 = x := by\n  '
        for action in ('skip','rfl'):
            r=verify(prefix,'trackD',action)
            self.assertEqual(r['why'],'verified',r)
        r=verify(prefix.replace('x + 0','x + 1'),'trackD','skip')
        self.assertEqual(r['why'],'lean_error',r)
