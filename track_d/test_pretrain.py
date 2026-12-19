import unittest
from unittest.mock import patch
from .pretrain import fits, name, selected, selection, KEYS, GRID
from .recipe_fit import rate


class TestPretrain(unittest.TestCase):
    def test_rates(self):
        for peak in [.0003,.0006,.001]:
            for step in (80,1760):
                self.assertAlmostEqual(rate(step,peak=peak),peak)
            for step in (1600,4800):
                self.assertAlmostEqual(rate(step,peak=peak),peak/10)

    def test_freeze(self):
        def fake(spec):
            size,a,seed,r = spec
            return {'records':[{'cal':0.5 if size=='pilot' else abs(r-6)}]}
        with patch('track_d.pretrain.check',side_effect=fake):
            decision = selection()['chosen']
        self.assertEqual(decision,{'pilot-T':3,'pilot-C':3,'large-T':6,'large-C':6})

    def test_reuse(self):
        from itertools import product
        for values in product(GRID, repeat=4):
            rates = dict(zip([s+'-'+a for s,a in KEYS],values))
            new = [v for g in ('tune3','tune6','confirm29','reference','confirm41')
                   for v in fits(g,rates)]
            self.assertEqual(len(new),len(set(new)))
            self.assertTrue(all(name(*spec).startswith('pretrain-') for spec in new))
            reuse = [(s,a,17,10) for s,a in KEYS]+[('pilot',a,29,10) for a in 'TC']
            required = [v for seed in (17,29,41) for v in selected(seed,rates)]
            self.assertTrue(set(required).issubset(new+reuse))
            for a in 'TC':
                self.assertIn(('large',a,29,10),new)

    def test_panel_plan(self):
        from .pretrain_eval import plans
        from .pretrain_report import effects, METRICS
        decision = {'pilot-T':10,'pilot-C':3,'large-T':3,'large-C':10}
        self.assertEqual(plans(17,decision)['pilot','T'][0],'recipe-pilot')
        self.assertEqual(plans(29,decision)['pilot','T'][0],'density-29')
        self.assertEqual(plans(29,decision)['large-ref','T'][0],'pretrain-29-ref')
        self.assertEqual(len(plans(41,decision)),4)
        sites = {0:dict(file='a'),1:dict(file='b')}
        events = {s+'-'+a:{k:({1} if (s,a)==('large','C') else set()) for k in METRICS}
                  for s,a in KEYS}
        result = effects(sites,events)
        self.assertEqual(result['interaction']['combined'],1)
