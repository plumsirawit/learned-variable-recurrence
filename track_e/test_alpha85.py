import datetime
import json
import unittest

from . import alpha_review85 as review, original
from .digest_offer import pin, encode


class AlphaPilot(unittest.TestCase):
    def test_reservation_margin(self):
        end = datetime.datetime.fromisoformat("2026-12-31T23:00:00+00:00")
        self.assertEqual(original.RESERVATION_STOP, end.timestamp() - 300)

    def test_owner_and_replay_pins(self):
        grants = review.run.grants
        root = grants.a.a.f.e.REPORTS
        receipt = json.loads((root / "alpha85.json").read_bytes())
        register = (root / "screening32.json").read_bytes()
        self.assertEqual(pin(register), grants.SPEC[3])
        self.assertEqual(receipt["grant"]["subset"], json.loads(register)[grants.SPEC[0]]["subset"])
        audit = receipt["readback"]
        self.assertEqual(receipt["grant"], audit["grant"])
        self.assertEqual(audit["lanes"], review.LANES)
        for lane, digest in review.LANES.items():
            record = audit["reports"][lane]
            self.assertEqual(pin(encode(record)), digest)
            self.assertEqual(record["grant"], pin(encode(audit["grant"])))
            self.assertEqual(record["build"], review.run.BUILD)
            self.assertEqual(record["passed"], audit["verified"])
            self.assertNotEqual(receipt["failed_before_lean"][lane], digest)
        self.assertEqual(sum(audit["holds"].values()) + audit["formal_pass"], 48)
        self.assertFalse(audit["admitted"] or audit["uses"] or audit["release"] or audit["training_authorization"])
