import unittest
from .round2 import groups, STRATEGIES


class StrategyTests(unittest.TestCase):
    def test_group_lock(self):
        rows = [
            dict(handle=(k, i), origins=[k, (k, i)])
            for k, n in STRATEGIES.items()
            for i in range(n)
        ]
        handles = {r["handle"] for r in rows}
        self.assertEqual(groups(rows, handles), STRATEGIES)
        with self.assertRaises(ValueError):
            groups(rows, handles - {rows[0]["handle"]})
        with self.assertRaises(ValueError):
            groups(rows[:-1] + [rows[0]], handles)
