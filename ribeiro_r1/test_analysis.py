"""Small fabricated outcomes, including two different file sizes."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import cell, compare, exact


class Analysis(unittest.TestCase):
    def setUp(self):
        self.panel = {("A", 1, "x"), ("B", 2, "y"), ("B", 3, "z")}
        self.rows = [dict(file=f, decl_line=i, decl=d, prefix=True, solved=False,
                          stats=dict(run=2, replay_calls=1), s=1) for f,i,d in sorted(self.panel)]

    def test_status(self):
        self.rows[0].update(solved=True, verified=False)
        self.rows[1].update(solved=True, verified=True)
        _, totals = cell(self.rows, self.panel)
        self.assertEqual(totals, dict(verified=1, solved=2, calls=9, clock_proxy=0))

    def test_reject(self):
        for bad in [[], self.rows*2, self.rows[:2]]:
            with self.assertRaises(ValueError):
                cell(bad, self.panel)
        for changes in [dict(prefix=False), dict(solved=True), dict(verified=True), dict(file="C")]:
            with self.assertRaises(ValueError):
                cell([dict(self.rows[0], **changes), *self.rows[1:]], self.panel)

    def test_exact_fallback(self):
        expected = {("A", 1)}
        with self.assertRaises(ValueError):
            cell(self.rows, self.panel, expected)
        self.rows[0]["prefix"] = False
        scores, _ = cell(self.rows, self.panel, expected)
        self.assertEqual(len(scores), 3)
        self.rows[1]["prefix"] = False
        with self.assertRaises(ValueError):
            cell(self.rows, self.panel, expected)

    def test_pairing(self):
        self.assertEqual(exact(0,0), 1)
        self.assertEqual(exact(6,0), 1/32)
        self.assertEqual(exact(710,710), 1)
        no = dict.fromkeys(self.panel, 0)
        yes = dict.fromkeys(self.panel, 1)
        cells = {(arm, s): yes if arm == "tied" else no for arm in ("tied","untied") for s in (1,2)}
        self.assertTrue(compare(self.panel, cells)["recommend_replication"])
        cells["tied", 2] = {k:int(k[0]=="A") for k in self.panel}
        cells["untied", 2] = yes
        result = compare(self.panel, cells)
        self.assertEqual(result["pp"], 100/6)
        self.assertEqual(result["ci95_pp"], [0,50])
        self.assertEqual(result["leave_one_file_out_pp"], [0,50])
        self.assertFalse(result["recommend_replication"])


if __name__ == "__main__":
    unittest.main()
