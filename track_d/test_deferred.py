"""Invariants of E55 diagnostic input and E57 deployment."""
import unittest
from .branch_probe import code
from .deferred_draw import spec,prompts
from .deferred_tree import action_order,initial
from .deferred_report import combined
from .search_tree import advance


class DeferredTest(unittest.TestCase):
    def test_opening(self):
        sym=['skip','simp','ext','aesop','constructor','norm_num']
        order=action_order('demo',sym,['sorry','ext','exact demo','rfl','omega'],0)
        self.assertEqual(order,[['s',t] for t in sym[:4]]+[['n','rfl'],['n','omega']])
        self.assertEqual(action_order('demo',sym,[],0),[['s',t] for t in sym])
        self.assertEqual(action_order('demo',sym,['rfl','omega'],1),
                         [['s','skip'],['n','rfl'],['s','simp'],['n','omega']])

    def test_probe_guards(self):
        prefix='import Mathlib\ntheorem demo : True := by\n  '
        for t in ('exact demo','sorry','apply a\n  run_tac x'):
            with self.assertRaises(ValueError):
                code(prefix,'demo',[],[t])
        with self.assertRaises(ValueError):
            code(prefix,'demo',['sorry'],['rfl'])

    def test_seed(self):
        self.assertEqual(spec('pilot',29,'broad',0)[2],spec('large',29,'compact',0)[2])
        self.assertNotEqual(spec('pilot',29,'broad',1)[2],spec('pilot',29,'broad',0)[2])
        with self.assertRaises(ValueError):
            spec('large',29,'compact',3)

    def test_short_circuit(self):
        closed,neural=initial('True'),initial('True')
        q=dict(why='verified',seconds=1.,audits=[dict(seconds=2.)]*2)
        for state,info in [(closed,{}),(neural,dict(slate=['rfl'],gen_s=1.,tokens=1))]:
            advance(state,state['frontier'][0],dict(info,retrieve_s=.1),[('s','rfl','k',q)])
        self.assertEqual(prompts({'root':closed}),{})
        a,_=combined([{'root':closed},{'root':neural}],{'root':{}},set(),set())
        self.assertEqual((a['dispatched'],a['count'],a['total']['tokens']),(0,1,0))
