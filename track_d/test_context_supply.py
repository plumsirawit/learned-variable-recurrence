import unittest
import torch
from .chars import Alphabet
from .context_supply import schedule,paired


class TestContextSupply(unittest.TestCase):
    def test_schedule(self):
        sets=[[34,35],[36]]
        x=schedule(29,34,sets,3)
        self.assertTrue(torch.equal(x,schedule(29,34,sets,3)))
        self.assertTrue((x[:,:28]<34).all())
        self.assertTrue((x[:,28:]>=34).all())
        self.assertEqual(int((x==36).sum()),6)

    def test_labels(self):
        a=Alphabet([])
        x,y=paired(a,'⊢ x','apply rule','[rule]\n')
        self.assertEqual(x[0],y[0][7:])
        with self.assertRaises(ValueError):
            paired(a,'z'*384,'rfl','[rule]\n')

    def test_resume_all_labels(self):
        from copy import deepcopy
        from pathlib import Path
        import tempfile
        from .model import Decoder,Config
        from .test_policy import Guard
        from .policy_fit import train
        torch.manual_seed(165)
        m=Decoder(Config(vocab=16,width=16,depth=1,heads=2,hidden=32,context=8))
        data=torch.randint(16,(8,2,8))
        indices=torch.randint(8,(4,32))
        spec=dict(steps=4,parent_sha='toy',arm='L',lr=.001,objective='all_actions')
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'
            train(deepcopy(m),data,indices,spec,a,Guard())
            with self.assertRaises(SystemExit):
                train(deepcopy(m),data,indices,spec,b,Guard(),pause_at=2)
            stats=train(deepcopy(m),data,indices,spec,b,Guard())
            self.assertEqual(stats['targets'],4*32*8)
            self.assertEqual(stats['neg'],0)
            self.assertNotIn('accuracy',stats['records'][-1])
            x,y=[torch.load(p/'last.pt',weights_only=True) for p in (a,b)]
            self.assertTrue(all(torch.equal(v,y['model'][k]) for k,v in x['model'].items()))

    def test_prompt_view(self):
        from .context_draws import view,tag
        d={'main':[dict(goal='g',context='[x]\n')]}
        for arm,goal in [('G','g'),('L','[x]\ng')]:
            name=tag('main','large',41,arm,1)
            self.assertEqual(view(name,d)['0'][0]['goal'],goal)
        self.assertEqual(d['main'][0]['goal'],'g')
        with self.assertRaises(ValueError):
            tag('test','large',41,'L',1)

    def test_copy_counts(self):
        from .context_diagnostics import copies
        d=copies('rw [x, x, name]', 'rw [name, x, name]', {'x'}, {'name'})
        self.assertEqual(d['hit'],2)
        self.assertEqual(d['hit_absent'],1)
        self.assertEqual(d['pred_new'],2)
        self.assertEqual(d['hit_new'],1)

    def test_adapted_alphabet(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from .decode import validate_alphabet,sha
        with tempfile.TemporaryDirectory() as d,patch('track_d.decode.ROOT',Path(d)):
            root=Path(d)
            (root/'alphabet.json').write_bytes(b'original')
            (root/'x').mkdir()
            stats=dict(step=5)
            (root/'x/summary.json').write_text(json.dumps(stats))
            spec=dict(objective='all_actions',alphabet=sha(b'original'))
            torch.save(dict(stats=stats,spec=spec),root/'x/last.pt')
            validate_alphabet('x')
            (root/'alphabet.json').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'alphabet drift'):
                validate_alphabet('x')
            (root/'x/summary.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'receipt'):
                validate_alphabet('x')
