from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
import torch
from .model import Decoder,Config
from .policy_data import schedules
from .policy_fit import train,criterion


class Guard:
    failed=False

    def stop(self):
        return False


class TestPolicy(unittest.TestCase):
    def test_pair_grad(self):
        logits=torch.zeros(32,1,2,requires_grad=True)
        y=torch.zeros(32,1,dtype=torch.long)
        for use in (False,True):
            logits.grad=None
            criterion(logits,y,use)[0].backward()
            self.assertTrue(logits.grad[16:24,0,0].lt(0).all())
            if use:
                self.assertTrue(logits.grad[24:,0,0].gt(0).all())
            else:
                self.assertEqual(logits.grad[24:].abs().sum(),0)

    def test_draws(self):
        sites,arms=schedules(29,50,[(0,[50],[51]),(1,[52],[53])],4)
        self.assertTrue(arms['V'].equal(arms['P']))
        self.assertTrue(arms['H'][:,16:24].equal(sites.view(-1,8)))
        self.assertTrue(arms['V'][:,16:24].equal(50+2*sites.view(-1,8)))
        for v in arms.values():
            self.assertTrue(v[:,:16].equal(arms['S'][:,:16]))
            self.assertTrue(v[:,24:].equal(arms['P'][:,24:]))

    def test_resume(self):
        torch.manual_seed(128)
        m=Decoder(Config(vocab=16,width=16,depth=1,heads=2,hidden=32,context=8))
        data=torch.randint(16,(8,2,8))
        indices=torch.randint(8,(4,32))
        spec=dict(steps=4,parent_sha='toy',arm='P',lr=.001)
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'
            train(deepcopy(m),data,indices,spec,a,Guard())
            with self.assertRaises(SystemExit):
                train(deepcopy(m),data,indices,spec,b,Guard(),pause_at=2)
            train(deepcopy(m),data,indices,spec,b,Guard())
            x,y=[torch.load(p/'last.pt',weights_only=True) for p in (a,b)]
            for k,v in x['model'].items():
                self.assertTrue(torch.equal(v,y['model'][k]))
            for k,v in x['opt']['state'].items():
                for name,z in v.items():
                    self.assertTrue(torch.equal(z,y['opt']['state'][k][name]))
            self.assertTrue(torch.equal(x['rng'],y['rng']))


class TestScoring(unittest.TestCase):
    def test_mask_and_order(self):
        from .policy_score import schedule,score,order
        from .scale_eval import nll
        from .chars import read
        alpha=read()
        torch.manual_seed(293)
        m=Decoder(Config(vocab=alpha.size,width=16,depth=1,heads=2,hidden=32,context=64)).eval()
        actions=['simp [h]','simp [z]']+['']*6
        entries=[(0,j,alpha.example('a',t)) for j,t in enumerate(actions) if t]
        v=score(m,schedule(entries,2,'cpu'),1,Guard())
        expected=nll(m,[w for i,j,w in entries])[0].tolist()
        self.assertEqual(expected,v['values'][0][:2])
        self.assertEqual(order([dict(acts=actions)],[[12.,9.]+[None]*6])[0][:2],[1,0])
        with self.assertRaises(ValueError):
            order([dict(acts=actions)],[[12.,None]+[None]*6])
