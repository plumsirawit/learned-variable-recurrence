from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch
from .lean_workers import LeanPool,permit


class TestAdmission(unittest.TestCase):
    def test_slots(self):
        lock=threading.Lock()
        current=peak=0
        with TemporaryDirectory() as d:
            def work(i):
                nonlocal current,peak
                with permit(3,Path(d)):
                    with lock:
                        current+=1
                        peak=max(current,peak)
                    time.sleep(.025)
                    with lock:
                        current-=1
                    return i
            with ThreadPoolExecutor(max_workers=10) as pool:
                self.assertEqual(list(pool.map(work,range(21))),list(range(21)))
            self.assertLessEqual(peak,3)
            self.assertEqual(current,0)

    def test_affinity(self):
        parent=os.sched_getaffinity(0)
        testcpu={min(parent)}
        with TemporaryDirectory() as d,patch('track_d.lean_workers.SHARED',Path(d)),patch(
                'track_d.lean_workers.profile',return_value=(2,testcpu)):
            with LeanPool(max_workers=1) as p:
                self.assertEqual(p.submit(os.sched_getaffinity,0).result(),testcpu)
                def fail():
                    raise ValueError('worker error')
                with self.assertRaises(ValueError):
                    p.submit(fail).result()
                self.assertEqual(p.submit(int,'3').result(),3)
        self.assertEqual(os.sched_getaffinity(0),parent)
