import json
import unittest
from .corpus import sha
from .f2_data import REPORT
from unittest.mock import patch
import torch
from track_d.model import Decoder, parameter_count
from .demo import CFG, LAST, clipped, Demonstrator, cursor, rate
from .f2_data import evidence


class Demo(unittest.TestCase):
    def test_guard(self):
        self.assertEqual(parameter_count(CFG), 126642432)
        with self.assertRaises(ValueError):
            Decoder(CFG)
        with patch.dict("os.environ", {"D2_GUARD": ""}), self.assertRaises(RuntimeError):
            Demonstrator()

    def test_schedule(self):
        info = evidence("green_verify")
        self.assertEqual(info["rows"], 55574)
        self.assertEqual(info["verified"]["labels"], 712212)
        self.assertEqual(cursor(16, [])["dense"], 1572864)
        with self.assertRaises(ValueError):
            cursor(LAST + 1, [])
        self.assertAlmostEqual(rate(29, 30, 20, 3e-4), 3e-5)
        self.assertAlmostEqual(rate(184, 185, 24, 3e-5), 3e-6)

    def test_pause(self):
        self.assertFalse(clipped([2.0] * 153, 153))
        self.assertTrue(clipped([2.0] * 154, 154))
        self.assertFalse(clipped([2.0] * 149 + [0.9] * 5, 154))

    def test_review(self):
        from .demo import review_alarm

        self.assertFalse(review_alarm([2.0] * 155, 155))
        self.assertTrue(review_alarm([2.0] * 154 + [22.0], 155))
        self.assertTrue(review_alarm([2.0] * 135 + [5.0] * 20, 155))
        self.assertTrue(review_alarm([2.0] * 55 + [0.0] * 1 + [2.0] * 95 + [0.0] * 4 + [2.0], 156))
        with self.assertRaises(ValueError):
            review_alarm([2.0] * 154, 154)

    def test_closed(self):
        from .guard import main

        for name in ("demo29", "demo29-reviewed"):
            with patch("sys.argv", ["guard", name]), self.assertRaisesRegex(
                RuntimeError, "complete"
            ):
                main()
        with patch.dict("os.environ", {"D2_GUARD": "demo29"}), self.assertRaisesRegex(
            RuntimeError, "complete"
        ):
            Demonstrator()

    def test_receipts(self):
        base = REPORT.parent
        result = base / "demo/result.json"
        run = json.loads(result.read_bytes())
        coverage = json.loads((base / "demo/coverage.json").read_bytes())
        ledger = json.loads((base / "lineage.json").read_bytes())
        entry = ledger["weights"]["demo29"]
        data = ledger["datasets"][entry["dataset"]]
        self.assertEqual(sha(result), entry["result_sha256"])
        self.assertEqual(run["outcome"], "finished")
        self.assertTrue(run["complete"] and run["all_finite"] and run["exact_recovery"])
        self.assertEqual(run["spec"]["manifest"], data["manifest"])
        self.assertEqual(coverage["tokenizer_sha256"], data["tokenizer"])
        self.assertEqual(coverage["tokenizer_node"], run["spec"]["tokenizer"])
        seen = {None: None}
        self.assertEqual([x["step"] for x in run["images"]], [16, 8, 16, 30, 130, 154, LAST])
        for im, record in zip(run["images"], entry["images"], strict=True):
            self.assertEqual(record["data_review_at_build"], im["data_review"])
            self.assertEqual(record["data_review"], "GREEN")
            self.assertFalse(record["training_authorization"])
            self.assertEqual(record["uses"], [])
            for field in im.keys() & record.keys() - {"data_review"}:
                self.assertEqual(im[field], record[field])
            self.assertEqual(im["parent_sha256"], seen[im["parent"]])
            seen[im["root"]] = im["sha256"]
            self.assertEqual(im["weight_rights"], "PENDING")
            self.assertFalse(im["release_approved"])
            self.assertEqual(
                im["optimizer_step"], im["step"] if im["step"] <= 30 else im["step"] - 30
            )
            self.assertEqual(im["slots"], 104)
        self.assertEqual(im["cursor"], dict(dense=2949120, batches=185, rows=17672, labels=712212))
        self.assertEqual(sum(coverage["held_parents"].values()), 3385)
        self.assertEqual(coverage["dense"]["content_seen"] + coverage["dense"]["eos_seen"], 2949121)

    def test_safety(self):
        finite = torch.stack(torch._foreach_norm([torch.ones(2, 3), torch.zeros(())], float("inf")))
        self.assertTrue(bool(torch.isfinite(finite).all()))
