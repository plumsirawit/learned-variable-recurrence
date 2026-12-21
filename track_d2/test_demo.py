import unittest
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

    def test_safety(self):
        finite = torch.stack(torch._foreach_norm([torch.ones(2, 3), torch.zeros(())], float("inf")))
        self.assertTrue(bool(torch.isfinite(finite).all()))
