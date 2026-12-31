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
            self.assertEqual(remaining(),100800-1800-124)

    def test_extension_keeps_history(self):
        prior=[dict(name='d1-char-wide-T',rc=0,gpu_h=10.55)]
        prior.extend(dict(name='d1-medium-example',rc=0,gpu_h=0) for _ in range(57))
        with patch('track_d.capacity.usage',return_value=prior):
            self.assertAlmostEqual(remaining(),62584)
            prior.append(dict(name='d1-medium-failed',rc=1,gpu_h=.2))
            self.assertAlmostEqual(remaining(),61862)

    def test_student_ceiling(self):
        from .model import Config, Decoder, parameter_count
        c=Config()
        self.assertEqual(parameter_count(c),sum(p.numel() for p in Decoder(c).parameters()))
        large=Config(width=768,heads=12,hidden=2048,depth=16)
        self.assertGreater(parameter_count(large),100_000_000)
        with patch('torch.nn.Embedding') as embedding,self.assertRaisesRegex(ValueError,'50M'):
            Decoder(large)
        embedding.assert_not_called()

    def test_amended_scope(self):
        import json
        from .capacity import usage
        data = [dict(agent='codex',name=n,rc=0,gpu_h=.2) for n in
                ('d1-e19-density-17','d1-medium-tune','d0-cutoff','d1-e14-recipe-large')]
        data.append(dict(agent='claude',name='d1-medium-other',rc=0,gpu_h=.3))
        with patch('track_d.capacity.COORD') as coord:
            (coord/'usage.jsonl').read_text.return_value='\n'.join(map(json.dumps,data))
            self.assertEqual(usage(),[data[i] for i in (0,1,3)])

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

    def test_open_states(self):
        import json
        from types import SimpleNamespace
        from .transition import classify,mentions
        self.assertTrue(mentions('Foo.one','simp [Bar.one]'))
        self.assertTrue(mentions('Foo.one','rw [one]'))
        self.assertFalse(mentions('Foo.one','rw [one_two]'))
        msg=dict(kind='Tactic.unsolvedGoals',data='unsolved goals\n⊢ True',severity='error',pos={'line':5})
        proc=SimpleNamespace(returncode=1,stdout=json.dumps(msg),stderr='')
        self.assertEqual(classify(proc,5),'open')
        self.assertEqual(classify(proc,4),'other_error')
        proc.stdout+='\n'+json.dumps(dict(msg,kind='other'))
        self.assertEqual(classify(proc,5),'other_error')
        proc.stdout=json.dumps(dict(msg,data='sorry ⊢ True'))
        self.assertEqual(classify(proc,5),'admission_warning')
        proc.stdout='unstructured'
        self.assertEqual(classify(proc,5),'unstructured')

    def test_followup(self):
        from .second_step import attempt
        args=({'decl':'target'},'x',dict(goal='A',opener='intro x'))
        with patch('track_d.second_step.check',return_value=['A']),patch('track_d.second_step.cold') as cold:
            self.assertEqual(attempt(*args,'simp [A.target]'),'unsupported')
            self.assertEqual(attempt(*args,'skip'),'unchanged')
            cold.assert_not_called()
        with patch('track_d.second_step.check',return_value=['B']),patch('track_d.second_step.cold',return_value={'verified':True}) as cold:
            self.assertEqual(attempt(*args,'simp'),'post')
            cold.assert_called_once_with('xintro x\n  ','target','simp',True)

    def test_no_open_transitions(self):
        from .progress_report import support
        action=dict(tac='grind',permitted=True,diagnostic=dict(status='error'))
        rec=dict(slots=dict(grind=0),checks=[action])
        counts,_=support([rec],'grind',{})
        self.assertEqual(counts['applicable'],0)
        action['diagnostic']['status']='changed'
        with self.assertRaises(ValueError):
            support([rec],'grind',{})

    def test_alternate_pair(self):
        from .capacity import plan
        from .capacity_metrics import names
        from .capacity_report import aggregate
        from .progress_report import report
        from pathlib import Path
        import json
        cfg=json.dumps(dict(rates=dict(reference=10,large=10,compute=3)))
        with patch.object(Path,'read_text',return_value=cfg):
            self.assertEqual(plan('alternate-pair'),names('alternate-pair'))
            self.assertEqual(names('alternate-pair'),[('reference',29,3),('large',29,3),('compute',29,10)])
        for f in [aggregate,report]:
            with self.assertRaises(ValueError):
                f(['paired','alternate-pair'])

    def test_partial_metadata(self):
        from .capacity_metrics import wait_trained
        from pathlib import Path
        import json
        rows=[json.dumps(dict(step=n,steps=12000,contended=False)) for n in (250,12000)]
        with patch('track_d.capacity_metrics.names',return_value=[('reference',29,3)]), \
             patch.object(Path,'read_text',side_effect=rows),patch.object(Path,'exists',return_value=True), \
             patch('track_d.capacity_metrics.blocked',return_value=False), \
             patch('track_d.capacity_metrics.check_run') as check,patch('time.sleep') as sleep:
            wait_trained('alternate-pair')
            sleep.assert_called_once()
            check.assert_called_once_with('reference',29,3)
