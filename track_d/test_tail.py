import contextlib
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import torch

from .data import sha
from .model import Config
from .recipe_data import BATCH
from .recipe_fit import train
from .test_recipe import Budget


class TestTail(unittest.TestCase):
    def test_stage_branch(self):
        cfg=Config(width=16,heads=2,depth=2,hidden=24,context=7)
        g=torch.Generator().manual_seed(59)
        x=torch.randint(259,(40,2,7),generator=g)
        x[:,1,:3]=-100
        data=dict(data=x,draws={'B':torch.randint(40,(40,BATCH),generator=g)},panels={'cal':x})
        with TemporaryDirectory() as tmp, contextlib.redirect_stdout(StringIO()):
            root=Path(tmp)
            def fit(name,limit,branch=None,lr=.001):
                train('toy','B',data,dict(sha256='',alphabet=''),Budget(limit),
                      toy=(cfg,20,40,root/name),branch=branch,peak=lr)
                return torch.load(root/name/'last.pt',weights_only=True)
            full=fit('original',41)
            parent=root/'original-stage1'/'last.pt'
            source=parent,sha(parent.read_bytes()),.001
            with self.assertRaises(SystemExit):
                fit('branch',8,source)
            recovered=fit('branch',21,source)
            self.assertEqual(recovered['stats']['inherited']['positions'],20*BATCH*7)
            self.assertEqual(recovered['stats']['probes'],full['stats']['probes'])
            self.assertEqual(recovered['opt']['param_groups'],full['opt']['param_groups'])
            for k,w in recovered['model'].items():
                self.assertTrue(torch.equal(w,full['model'][k]))
            for k,s in recovered['opt']['state'].items():
                for nk,v in s.items():
                    self.assertTrue(torch.equal(v,full['opt']['state'][k][nk]))
            small=fit('slow',21,source,.00025)
            self.assertNotEqual(small['stats']['probes'][-1],full['stats']['probes'][-1])
            self.assertEqual(small['stats']['targets'],full['stats']['targets'])
            for wrong in ((parent,'wrong',.001),(parent,source[1],.0001)):
                with self.assertRaises(ValueError):
                    fit('bad',21,wrong)
