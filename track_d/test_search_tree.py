import unittest
from .search_lean import script
from .search_tree import initial,slate,advance


class Tree(unittest.TestCase):
    def test_sequence(self):
        self.assertEqual(slate('q',['skip','ext','simp','apply a'],['simp','apply b'],4),
                         [['s','skip'],['s','ext'],['n','simp'],['n','apply b']])
        self.assertEqual(slate('q',['',''],['apply q','simp [A.q]','sorry','rfl'],4),[['n','rfl']])
        self.assertEqual(script('q',['skip','rfl']).count('all_goals'),2)
        for path in ([],['apply x','run_tac x'],['rfl']*5,['apply B.q'],['rfl\n  sorry']):
            with self.assertRaises(ValueError):
                script('q',path)

    def test_branching(self):
        def rec(why,goal):
            return 'n','rfl','k',dict(why=why,goal=goal,seconds=1,audits=[])
        s=initial('g')
        advance(s,s['frontier'][0],{},[rec('open','g'),rec('open','x'),rec('open','y')])
        self.assertEqual(s['history'][0]['calls'][0]['why'],'duplicate')
        self.assertEqual(s['frontier'][0][-1],'x')
        advance(s,s['frontier'][0],{},[rec('open','z'),rec('open','y')])
        self.assertEqual(s['frontier'][0][-1],'z')
        advance(s,s['frontier'][0],{},[rec('verified',''),rec('open','extra')])
        self.assertTrue(s['won'])
        self.assertFalse(s['frontier'])
        self.assertEqual(len(s['history'][-1]['calls']),1)
