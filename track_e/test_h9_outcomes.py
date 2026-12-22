from unittest import TestCase
from unittest.mock import patch
from . import h9_outcomes as h


class Checks(TestCase):
    def pair(self, *, second, digest):
        a = dict(
            lane="a",
            receipt="a",
            files={"partial": 1},
            submitted=2,
            passed=1,
            coverage={},
        )
        b = dict(a, lane="b", receipt=digest)
        with patch.object(h, "lane", side_effect=[(a, {"id"}), (b, second)]):
            return h.compare(None, None, ["p", "q"])

    def test_partial_is_not_a_grant(self):
        result = self.pair(second={"id"}, digest="a")
        self.assertEqual(result["pending"], 1)
        self.assertFalse(
            result["uses"] or result["admitted"] or result["training_authorization"]
        )

    def test_different_ids_or_outcomes(self):
        for second, digest in [({"other"}, "a"), ({"id"}, "b")]:
            with self.assertRaises(ValueError):
                self.pair(second=second, digest=digest)

    def test_reject_legacy(self):
        with patch.object(h.transport, "read", return_value=b"{}"):
            with self.assertRaises(ValueError):
                h.lane(None, lambda: None, "a", "0" * 64)
