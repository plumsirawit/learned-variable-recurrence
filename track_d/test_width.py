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
