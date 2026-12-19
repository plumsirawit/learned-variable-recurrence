import unittest
import torch
from .train import PAD, SEP
from .disjoint import exclude
from .joint_audit import covered


class Joint(unittest.TestCase):
    def test_other_action_same_goal(self):
        a=torch.tensor([[[10,SEP,1,PAD]],[[10,SEP,2,3]],[[10,1,SEP,2]],[[1,SEP,2,PAD]]])
        kept,info=exclude(a,torch.tensor([[1,1]]))
        self.assertEqual(kept.tolist(),[2,3])
        self.assertEqual(info['available'],9)
        self.assertEqual(info['supervised_prompts'],1)

    def test_block_boundary(self):
        rows=torch.arange(4)
        lengths=torch.tensor([510,2,508,2])
        full,whole=covered(rows,lengths,torch.tensor([True,True]))
        self.assertEqual(full.tolist(),[0,1,2])
        self.assertEqual(whole.tolist(),[0,2])
        full,whole=covered(rows,lengths,torch.tensor([True,False]))
        self.assertEqual(full.tolist(),[0])

    def test_joint_layout(self):
        from .joint_fit import schedule, name, PARAMS
        from .joint_eval import comparisons, group
        self.assertEqual(schedule('broad'),(6400,9600))
        self.assertEqual(schedule('long'),(29194,32394))
        self.assertLess(abs(PARAMS['pilot']*32394/(PARAMS['large']*9600)-1),.00005)
        with self.assertRaises(ValueError):
            name('large',29,'long')
        self.assertEqual(group('long',41),('joint-long-41','pilot',{'long':'joint-pilot-41-long'}))
        self.assertEqual(len(list(comparisons(False))),11)
        self.assertEqual(len(list(comparisons(True))),13)

    def test_schedule_probe(self):
        import contextlib
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from .model import Config
        from .recipe_fit import train
        from .recipe_report import trajectory
        from .recipe_data import BATCH
        from .test_recipe import Budget
        cfg=Config(width=16,heads=2,depth=2,hidden=32,context=7)
        rows=torch.randint(259,(40,2,7))
        data=dict(data=rows,draws={'long':torch.randint(40,(23,BATCH))},panels={'cal':rows,'train':rows})
        with TemporaryDirectory() as d, contextlib.redirect_stdout(StringIO()):
            train('toy','long',data,dict(sha256='',alphabet=''),Budget(24),
                  toy=(cfg,13,23,Path(d)/'long'))
            with patch('track_d.recipe_report.ROOT',Path(d)):
                result=trajectory('long',(13,23))
                self.assertEqual(result['stages'][0]['targets'],13*BATCH*7)
                self.assertEqual(result['stages'][1]['targets'],10*BATCH*7)
                with self.assertRaises(ValueError):
                    trajectory('long')
