import unittest
from unittest.mock import patch
import torch
from .long_audit import check_cycle
from .long_fit import budget
from .exposure_plan import component


class Long(unittest.TestCase):
    def test_nested(self):
        for length in (26,102):
            x=component(7,length,75,121)
            n=min(75,length)
            check_cycle(x['broad'],7,length,n)
            check_cycle(x['compact'],7,length,n//4)
            self.assertTrue(torch.equal(x['broad'][:n//4],x['compact'][:n//4]))
            x['broad'][0]=x['broad'][1]
            with self.assertRaises(ValueError):
                check_cycle(x['broad'],7,length,n)

    def test_stops(self):
        with patch('track_d.long_fit.remaining',return_value=5000),patch('track_d.long_fit.usage',return_value=[
                dict(name='d1-medium-longfit-failed',gpu_h=4.3)]),patch('track_d.long_fit.END',1e11):
            with self.assertRaises(SystemExit):
                budget('large')
            self.assertEqual(budget('pilot'),1350)
