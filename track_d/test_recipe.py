import contextlib
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import torch
from .model import Config
from .recipe_data import BATCH, PHASE, schedules
from .recipe_fit import rate, train


class Budget:
    failed = False

    def __init__(self, n):
        self.n = n

    def stop(self):
        self.n -= 1
        return self.n <= 0


class TestRecipe(unittest.TestCase):
    def test_draws(self):
        d = schedules(dict(action=90, proof=6, premise=4, lang=31884))
        self.assertTrue(torch.equal(d['T'][:,:16], d['B'][:,:16]))
        for a in ('B','C'):
            self.assertTrue(torch.equal(d['T'][PHASE:], d[a][PHASE:]))
        self.assertEqual(d['C'][:PHASE].unique().numel(), 31884)
        self.assertGreaterEqual(int(d['C'][:PHASE].min()), 100)
        self.assertAlmostEqual(rate(PHASE), .0001)
        self.assertAlmostEqual(rate(PHASE+160), .001)

    def test_multiline(self):
        from .recipe_eval import multiline
        row = {'decl':'sample'}
        self.assertEqual(multiline(row,'intro x\n  rfl'), 'intro x\n  rfl')
        for script in ['sorry\nrfl','skip\nexact sample','skip\nexact Foo.sample',
                       'skip\n#eval 3','skip\naxiom bad : False','skip\n  --foo','rfl']:
            self.assertIsNone(multiline(row,script))

    def test_resume(self):
        cfg = Config(width=16, heads=2, depth=2, hidden=24, context=7)
        data = torch.randint(0, 259, (40,2,7))
        data[:,1,:3] = -100
        bundle = dict(data=data, draws={'B':torch.randint(40, (40,BATCH))}, panels={'cal':data})
        with TemporaryDirectory() as tmp, contextlib.redirect_stdout(StringIO()):
            def fit(name, n):
                train('toy','B',bundle,dict(sha256='',alphabet=''),Budget(n),
                      toy=(cfg,20,40,Path(tmp)/name))
                return torch.load(Path(tmp)/name/'last.pt', weights_only=True)
            full = fit('full', 41)
            with self.assertRaises(SystemExit):
                fit('resume', 13)
            with self.assertRaises(SystemExit):
                fit('resume', 7)
            part = fit('resume', 21)
            self.assertEqual(part['stats']['targets'], 40*BATCH*4)
            self.assertEqual(full['stats']['probes'], part['stats']['probes'])
            for k, v in full['model'].items():
                self.assertTrue(torch.equal(v,part['model'][k]))
            self.assertGreater(part['stats']['probes'][0]['0.down.relative_step'], 0)
            self.assertEqual(int(part['opt']['state'][0]['step']),20)
