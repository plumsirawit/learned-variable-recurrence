import unittest
from unittest.mock import patch
from .capacity import remaining
from .capacity_metrics import measure_ids
from .capacity_panel import summarize
from .replicate import generate


class Capacity(unittest.TestCase):
    def test_billing(self):
        with patch('track_d.capacity.usage',return_value=[
                dict(name='d1-char-wide-T',rc=0,gpu_h=.2),dict(name='d1-e14-x',rc=1,gpu_h=.3)]):
            self.assertEqual(remaining(),14400-1800-124)

    def test_identifier_counts(self):
        m=measure_ids('simp [x, x, y]','simp only [x, z]',{'x'},{'x','y'})
        self.assertEqual([m[k] for k in ('head','true','pred','hit','true_unseen','hit_visible')],
                         [1,2,3,1,1,1])

    def test_replay(self):
        rec=dict(slots={'m':0},checks=[dict(diagnostic={'status':'changed'},permitted=True,
                 direct={'verified':False,'seconds':2},post={'verified':True,'seconds':1})])
        report=summarize([rec])['m']
        self.assertEqual(report['direct'],0)
        self.assertEqual(report['followup'],1)
        self.assertEqual(report['check_s'],3)

    def test_output_directory(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from .control import ROOT
        with TemporaryDirectory(dir=ROOT) as path, patch('track_d.replicate.load'),patch('track_d.replicate.read'):
            with patch('track_d.replicate.ROOT',Path(path)):
                (Path(path)/'toy').mkdir()
                (Path(path)/'toy/last.pt').write_bytes(b'checkpoint')
                self.assertEqual(generate('toy',[],[],output=Path(path)),{})
                self.assertTrue((Path(path)/'decode-toy').is_dir())
