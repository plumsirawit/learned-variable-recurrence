import unittest
import torch
from .cached import Cache
from .model import Decoder, Config
from .width import configure, groups, set_rate


class TestWidth(unittest.TestCase):
    def test_anchor(self):
        model = Decoder(Config(width=320,hidden=864,depth=1,heads=8))
        x = torch.randint(259,(3,7))
        before = model(x)
        ratios = configure(model,'transfer',initialize=True)
        self.assertTrue(torch.equal(before,model(x)))
        self.assertEqual(set(ratios.values()),{1.})

    def test_large(self):
        model = Decoder(Config(width=512,hidden=1376,depth=1,heads=8))
        ratios = configure(model,'transfer',initialize=True)
        optimizer = torch.optim.AdamW(groups(model,ratios))
        set_rate(optimizer,.001)
        ids = []
        for g in optimizer.param_groups:
            self.assertAlmostEqual(g['lr']*g['weight_decay'],.0001)
            ids.extend(id(p) for p in g['params'])
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),{id(p) for p in model.parameters()})
        self.assertEqual(ids.count(id(model.embed.weight)),1)
        self.assertEqual(model.logit_scale,.625)
        self.assertEqual(ratios[model.layers[0].qkv.weight],1.6)
        self.assertAlmostEqual(ratios[model.layers[0].down.weight],1376/864)
        x = torch.randint(259,(2,9))
        c = Cache(model)
        y = c.forward(x,torch.tensor([9,5]))
        for i,n in enumerate([9,5]):
            torch.testing.assert_close(y[i],model(x[i:i+1,:n],last=True)[0],atol=2e-5,rtol=2e-5)
        z = torch.randint(259,(2,1))
        y = c.forward(z)
        for i,n in enumerate([9,5]):
            tokens = torch.cat((x[i:i+1,:n],z[i:i+1]),dim=1)
            torch.testing.assert_close(y[i],model(tokens,last=True)[0],atol=2e-5,rtol=2e-5)

    def test_train_resume_and_reload(self):
        import contextlib
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from .recipe_fit import train
        from .recipe_data import BATCH
        from .scale_eval import load
        from .test_recipe import Budget
        cfg = Config(width=64,heads=8,depth=2,hidden=160,context=9)
        batch = torch.randint(259,(32,2,9))
        bundle = dict(data=batch,draws={'C':torch.randint(32,(20,BATCH))},panels={'cal':batch})
        with TemporaryDirectory() as d, contextlib.redirect_stdout(StringIO()):
            def fit(label,limit):
                train('toy','C',bundle,dict(sha256='',alphabet=''),Budget(limit),
                      toy=(cfg,10,20,Path(d)/label),mode='transfer',peak=.0003)
            fit('full',21)
            with self.assertRaises(SystemExit):
                fit('part',13)
            fit('part',21)
            with patch('track_d.scale_eval.ROOT',Path(d)):
                full,part = load('full'),load('part')
            self.assertEqual(part.logit_scale,5.)
            self.assertIsNotNone(part.layers[0].attention_scale)
            self.assertTrue(torch.equal(full(batch[:,0]),part(batch[:,0])))
            state = torch.load(Path(d)/'part/last.pt',weights_only=True)
            self.assertEqual(state['spec']['lr'],.0003)
            for group in state['opt']['param_groups']:
                self.assertAlmostEqual(group['lr']/group['lr_scale'],.00003)

    def test_transfer_gate(self):
        from unittest.mock import patch
        from .transfer import decision
        standard = {'chosen':{'pilot-C':6},'cal':{'large-C':{'3':1.,'6':1.,'10':1.2}}}
        with patch('track_d.transfer.selection',return_value=standard),patch('track_d.transfer.read',return_value=standard):
            with patch('track_d.transfer.check',return_value=1.1):
                self.assertEqual(decision()['rate'],3)
                self.assertTrue(decision()['confirm'])
            with patch('track_d.transfer.check',return_value=1.11):
                self.assertFalse(decision()['confirm'])
