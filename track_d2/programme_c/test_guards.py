import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .card import journal_used
from .estimate import estimate


class Guards(unittest.TestCase):
    def test_full_charge_until_settled(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"card-a.start").write_text(json.dumps({"bound":180}))
            self.assertEqual(journal_used(root),180)
            end = root/"card-a.end"
            end.write_text(json.dumps({"seconds":11}))
            self.assertEqual(journal_used(root),11)
            for n in (-1,181):
                end.write_text(json.dumps({"seconds":n}))
                with self.assertRaises(ValueError):
                    journal_used(root)

    def test_budget(self):
        rows = estimate()["scenarios"]
        self.assertEqual(len(rows),18)
        self.assertEqual([v["fits"] for v in rows[::3]],[6,10,12,9,15,18])
        self.assertEqual(rows[6]["search_cpu_h"],384)
        self.assertEqual(rows[8]["search_cpu_h"],1536)
        self.assertEqual(rows[-1]["searches"],36)

    def test_portable(self):
        from .portable import slot
        jobs = [slot(i) for i in range(12)]
        self.assertEqual(len({(j["arm"], j["seed"]) for j in jobs}),12)
        self.assertFalse(any(j["execution"] for j in jobs))
        self.assertEqual(len({j["manifest"] for j in jobs}),1)
        for bad in (-1,12,True):
            with self.assertRaises(ValueError):
                slot(bad)

    def test_reserve_boundary(self):
        from itertools import combinations
        from .prefix import rank, upper, rows, C21

        train = sorted((str(i) for i in range(9)),key=rank)
        for pool in combinations(train,5):
            exclude = set(train)-set(pool)
            n = upper(train,[],pool[:3],exclude)
            self.assertEqual(n,len(train)-2)
            self.assertLessEqual(upper(train,[],pool[:3],[]),n)
        with self.assertRaises(ValueError):
            rows(b"[]",C21,1540,{},rank,1)

    def test_science_order(self):
        import numpy as np
        from .sampler import stream

        for n in (16, 63, 64, 65, 193):
            lengths = [i % 9 for i in range(n)]
            ids = [i for p in (1,2,3,4)
                   for i in np.random.Generator(np.random.PCG64(2000+p)).permutation(n).tolist()]
            batches = [sorted(ids[j:j+64], key=lengths.__getitem__) for j in range(0,4*n-63,64)]
            for cursor in range(len(batches)+1):
                self.assertEqual(list(stream(lengths,2,cursor)),batches[cursor:])
            with self.assertRaises(ValueError):
                list(stream(lengths,2,len(batches)+1))
