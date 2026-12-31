import unittest
from decimal import Decimal
from . import cpu_budget as budget


class BudgetTest(unittest.TestCase):
    def test_cap_and_boundaries(self):
        self.assertEqual(budget.LIMIT, 800)
        self.assertEqual(budget.MILESTONES, (140, 180, 220, 260, 296, 320, 800))
        for mark in budget.MILESTONES[:-1]:
            budget.check_room(mark * 3600 - 3, mark, 1, 4)
        budget.check_room(800 * 3600 - 4, 800, 1, 4)
        with self.assertRaises(ValueError):
            budget.check_room(800 * 3600 - 3, 800, 1, 4)
        with self.assertRaises(ValueError):
            budget.check_room(0, 270, 1, 1)

    def test_parallel_fits_and_validity(self):
        # Existing fit holds all but a fraction of a second up to 180 h.
        used = Decimal("632795.521")
        active = [(1, 15204), (1, 15204), (1, 26000)]
        budget.check_room(used, 800, 600, 1, active)
        with self.assertRaises(ValueError):
            budget.check_room(800 * 3600 - 600, 800, 600, 1, active)

    def test_delayed_review(self):
        import hashlib
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger"
            reviews = Path(tmp) / "reviews"
            policy = json.loads(budget.REVIEWS.read_text())
            # Keep the original 140 h prefix. Test reporting after crossing 180.
            policy["reviews"] = policy["reviews"][:1]
            rows = budget.LEDGER.read_bytes().splitlines(keepends=True)
            rows = rows[:policy["reviews"][0]["ledger_lines"]]
            rows.append(b"day\ttest\t151200\t151200\t0\tdone\n")
            ledger.write_bytes(b"".join(rows))
            reviews.write_text(json.dumps(policy))
            used, limit = budget.state(ledger, reviews)
            self.assertGreater(used, 180 * 3600)
            self.assertEqual(limit, 800)
            self.assertEqual(budget.accounting(ledger, reviews)[1][0], 180)
            policy["reviews"].append(dict(
                hours=180, ledger_lines=len(rows),
                ledger_sha256=hashlib.sha256(ledger.read_bytes()).hexdigest(),
                cost="test", coverage="test", decision="continue"
            ))
            report = policy["reviews"][-1]
            report["yield"] = "test"
            reviews.write_text(json.dumps(policy))
            self.assertEqual(budget.accounting(ledger, reviews)[1][0], 220)
            self.assertEqual(budget.state(ledger, reviews), (used, 800))
            ledger.write_bytes(ledger.read_bytes().replace(b"day\ttest", b"day\tedit"))
            with self.assertRaises(ValueError):
                budget.state(ledger, reviews)

    def test_preparation_deadline(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.multiple(budget, ROOT=root, LEDGER=root / "ledger", CUTOFF=10**11), \
                    patch.object(budget, "check"), patch.object(budget, "state", return_value=(296 * 3600, 800)), \
                    patch.object(budget.os, "sched_getaffinity", return_value={1}), \
                    patch.object(budget.time, "time", return_value=budget.PREP_END - 10):
                with self.assertRaises(ValueError), budget.reserve("pc_late", 10, 1):
                    self.fail()
                with budget.reserve("other", 1, 1):
                    pass
                with budget.reserve("pc_test", 9, 1):
                    pass

    def test_overlap(self):
        self.assertEqual(budget.CORES, 128)
        budget.check_room(0, 140, 120, 128)
        budget.check_room(0, 140, 120, 8, [(120, 1)])
        with self.assertRaises(ValueError):
            budget.check_room(0, 140, 1, 129)
        for used, active in [(0, [(121, 1)]), (800 * 3600 - 960, [(1, 1)])]:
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

    def test_followup_a_settled_and_active(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        self.assertEqual(budget.FOLLOWUP_A_HOURS, 500)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "ledger"
            log.write_text(
                "end_utc\tjob\twall_s\tcpu_s\tgpu_s\tresult\n"
                "day\teval_fa_done\t1\t1799990\t0\tdone\n"
                "day\tother\t1\t20\t0\tdone\n"
            )
            with patch.multiple(budget, ROOT=root, LEDGER=log, CUTOFF=10**11), \
                    patch.object(budget, "check"), patch.object(budget, "state", return_value=(1800010, 800)), \
                    patch.object(budget.os, "sched_getaffinity", return_value={1}):
                with budget.reserve("other_live", 30, 1), budget.reserve("eval_fa_first", 3, 2):
                    with self.assertRaises(ValueError), budget.reserve("eval_fa_over", 5, 1):
                        self.fail()
                    with budget.reserve("eval_fa_exact", 2, 2):
                        pass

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
