import unittest
from unittest.mock import patch
from .restarts import candidate
from .restart_report import calls, matched, score, merge, winners


def rec(key,good):
    return key,dict(why='verified' if good else 'lean_error',check_s=2,repeat_s=2 if good else 0)


class TestRestarts(unittest.TestCase):
    @patch('track_d.restarts.unbalanced',return_value=False)
    def test_composite(self,check):
        item=(2,dict(decl='lemma1'),'prefix','simp [x]')
        self.assertIsNone(candidate(item,'simp [lemma1]'))
        self.assertIsNone(candidate(item,'skip\n  sorry'))
        self.assertTrue(candidate(item,'rfl')[-1].startswith('simp [x]\n  rfl\n'))
        self.assertNotEqual(candidate(item,'rfl')[0],candidate((*item[:3],''),'rfl')[0])

    def test_matching(self):
        a,b=rec('a',False),rec('b',True)
        p={0:[None,a,a,b],1:[a,None,None,None]}
        q={0:[a,None,None,None],1:[b,None,None,None]}
        r=matched(p,q,{i:dict(file='x') for i in p},set())
        self.assertEqual((r['calls'],r['x'],r['y']),(2,0,1))
        self.assertEqual(len(calls(p[0])),2)
        self.assertEqual(winners(p),{0})
        self.assertEqual(score(p,set())['calls'],3)
        self.assertEqual(winners(merge(p,q)),{0,1})
        self.assertEqual(score(merge(p,q),{0})['extra'],1)
