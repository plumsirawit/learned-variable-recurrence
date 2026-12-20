import unittest
from .local_supply import names
from .supply_confirm import paired


class TestSupply(unittest.TestCase):
    def test_pair(self):
        a,b='lean_error','verified'
        self.assertTrue(paired([a,a,b,a]))
        for reasons in ([b,a,b,a],[a,b,b,a],[a,a,b,'timeout'],[a,a,a,'ineligible']):
            self.assertFalse(paired(reasons))

    def test_prefix(self):
        row=dict(line=4,decl='new')
        p='def x := 0\nlemma y : x = 0 := rfl\nlemma z : True := by trivial\ntheorem new : True := by\n  '
        self.assertEqual(names(p,row),['z','y','x'])
