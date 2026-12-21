import unittest
from unittest.mock import Mock
from . import suffix21 as s
from .test_production import check


class SuffixChecks(unittest.TestCase):
    def setUp(self):
        self.pre = " by\n  intro h\n  "
        self.row = dict(
            name="abc",
            head="theorem abc : True → True :=",
            body=self.pre + "have h2 := h\n  exact h2",
            line=1,
            id="a" * 64,
        )
        self.job = (self.row["id"], ([], self.row), self.pre, "abc")
        self.tok = Mock()
        self.tok.encode.return_value.ids = [1, 2, 3]
        self.tok.decode.return_value = self.pre + s.MENU[0]

    def trial(self, i=0, status="pass"):
        t = check(status=status)
        item = ([], s.replacement(self.row, self.pre, s.MENU[i]))
        for n, c in enumerate(t["checks"]):
            text, name = s.q.isolated.prefix(*item, None, bool(n), preserve=True)
            c["source"] = s.q.digest(text + "#check " + name + "\n")
        return t

    def test_closed_replacement(self):
        for pre, action in [
            (self.pre, "sorry"),
            (self.pre, "grind\n#exit"),
            (" by x ", "simp"),
            (self.pre.rstrip(), "simp"),
        ]:
            with self.assertRaises(ValueError):
                s.replacement(self.row, pre, action)

    def test_source_and_type(self):
        self.assertEqual(s.verify(self.job, [self.trial()], self.tok)["positions"], 3)
        bad = self.trial()
        bad["checks"][1]["source"] = "edited"
        with self.assertRaises(ValueError):
            s.verify(self.job, [bad], self.tok)
        with self.assertRaises(ValueError):
            s.verify((*self.job[:3], "wrong target"), [self.trial()], self.tok)
        self.tok.decode.return_value = "changed"
        with self.assertRaises(ValueError):
            s.verify(self.job, [self.trial()], self.tok)

    def test_fixed_order_and_stop(self):
        for attempts in [
            [],
            [self.trial(1)],
            [self.trial(), self.trial(1)],
            [self.trial(status="rejected")],
        ]:
            with self.assertRaises(ValueError):
                s.verify(self.job, attempts, self.tok)
        self.assertIsNone(s.verify(self.job, [self.trial(status="timeout")], self.tok))
        self.assertIsNone(
            s.verify(self.job, [self.trial(i, "rejected") for i in range(3)], self.tok)
        )
