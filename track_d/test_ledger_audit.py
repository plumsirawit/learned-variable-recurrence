import unittest
from .ledger_audit import reconcile,artifacts


class TestLedger(unittest.TestCase):
    def test_turns(self):
        data=b'id\tcpu_seconds\tgpu_h\twall_s\nD0-a\tNA\t0.5\t1800\n'
        t=dict(name='example',start='2026-12-19T09:00:00+01:00',end='2026-12-19T09:30:00+01:00',gpu_h=.5)
        self.assertEqual(reconcile(data,[t])['missing_cpu'],['D0-a'])
        for turns in [[],[t,t],[dict(t,gpu_h=.6)]]:
            with self.assertRaises(ValueError):
                reconcile(data,turns)

    def test_manifest(self):
        for path in [b'../other',b'/tmp/misc']:
            with self.assertRaises(ValueError):
                artifacts(b'1'*64+b'  '+path+b'\n')
