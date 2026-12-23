import unittest
from decimal import Decimal
from . import cpu_budget as budget


class BudgetTest(unittest.TestCase):
    def test_cap_and_boundaries(self):
        self.assertEqual(budget.MILESTONES, (140, 180, 220, 260, 280))
        for mark in budget.MILESTONES:
            budget.check_room(mark * 3600 - 4, mark, 1, 4)
            with self.assertRaises(ValueError):
                budget.check_room(mark * 3600 - 3, mark, 1, 4)
        with self.assertRaises(ValueError):
            budget.check_room(0, 270, 1, 1)

    def test_ringfence(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.multiple(budget, ROOT=root, LEDGER=root / "ledger", CUTOFF=10**11), \
                    patch.object(budget, "check"), patch.object(budget, "state", return_value=(220 * 3600, 260)), \
                    patch.object(budget.os, "sched_getaffinity", return_value={1}), \
                    patch.object(budget.time, "time", return_value=budget.PREP_END - 10):
                for task, seconds in [("other", 1), ("pc_late", 10)]:
                    with self.assertRaises(ValueError), budget.reserve(task, seconds, 1):
                        self.fail()
                with budget.reserve("pc_test", 9, 1):
                    pass

    def test_overlap(self):
        self.assertEqual(budget.CORES, 128)
        budget.check_room(0, 140, 120, 128)
        budget.check_room(0, 140, 120, 8, [(120, 1)])
        with self.assertRaises(ValueError):
            budget.check_room(0, 140, 1, 129)
        for used, active in [(0, [(121, 1)]), (140 * 3600 - 960, [(1, 1)])]:
            with self.assertRaises(ValueError):
                budget.check_room(used, 140, 120, 8, active)

    def test_live_ledger(self):
        used, mark = budget.state()
        self.assertGreaterEqual(used, Decimal("307966.421"))
        self.assertLessEqual(used, mark * 3600)

    def test_bad_charges(self):
        header = budget.LEDGER.read_text().splitlines()[0]
        for x in ("-1", "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                budget.total([header, "x\ttest\t1\t" + x + "\t0\tdone"])

    def test_reservations_and_failure(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "ledger"
            with patch.multiple(budget, ROOT=root, LEDGER=log, CUTOFF=10**11), \
                    patch.object(budget, "check"), patch.object(budget, "state", return_value=(0, 140)), \
                    patch.object(budget.os, "sched_getaffinity", return_value={1}):
                with self.assertRaises(RuntimeError):
                    with budget.reserve("probe", 20, 20):
                        with self.assertRaises(ValueError):
                            with budget.reserve("overlap", 20, 109):
                                self.fail()
                        with self.assertRaises(ValueError):
                            with budget.reserve("probe", 20, 1):
                                self.fail()
                        raise RuntimeError("failure")
                self.assertIn("failed", log.read_text())
                self.assertEqual(len(list((root / "cpu22").glob("*.end"))), 1)
                (root / "cpu22/orphan.start").write_text('{"name":"prior","cores":128,"seconds":10}')
                with self.assertRaises(ValueError):
                    with budget.reserve("other", 1, 1):
                        self.fail()

    def test_eopt(self):
        from unittest.mock import patch

        with patch.dict(budget.os.environ, CUDA_VISIBLE_DEVICES=""), patch.object(
            budget.time, "time", return_value=budget.PREP_END - 10
        ):
            budget.eo_room(0, [(4, 1)], 1, 124)
            budget.eo_room(115200 - 36, [(4, 1)], 8, 4)
            for used, sec, cores in [(115165, 8, 4), (0, 10, 1), (0, 1, 125)]:
                with self.assertRaises(ValueError):
                    budget.eo_room(used, [(4, 1)], sec, cores)
            with patch.dict(budget.os.environ, CUDA_VISIBLE_DEVICES="0"), self.assertRaises(ValueError):
                budget.eo_room(0, [], 1, 1)
