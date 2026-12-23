"""Synthetic wire fixtures for request preparation and safe continuation."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import h9_prefix as p


class Prefix(unittest.TestCase):
    def setUp(self):
        self.source = b"theorem probe : True := by trivial"
        self.span = [0, 21, 23, 24, len(self.source)]
        self.target = [self.span, "probe", p.r.rr.e.ej.digest("True"), [], "fixture"]
        self.plan = dict(
            source=p.pin(self.source),
            targets=[[len(self.source), self.target]],
            submitted=1,
        )
        self.wire, self.wanted = p.request(self.source, json.loads(p.encode(self.plan)))

    def reply(self, name="probe", ax=None):
        return (
            b"CHECKED "
            + p.encode([self.span, name, "True", ax or []])
            + b"\nCOMPLETE\n"
        )

    def test_request(self):
        self.assertEqual(
            self.wire, str(len(self.source)).encode() + b" probe\0" + self.source
        )
        with self.assertRaises(ValueError):
            p.request(self.source + b" ", self.plan)

    def test_duplicates(self):
        self.plan["targets"] *= 2
        with self.assertRaises(ValueError):
            p.request(self.source, self.plan)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            p.validate(self.reply()[:-1], self.wanted, 1)

    def test_wrong_target_and_axioms(self):
        for raw in [self.reply("other"), self.reply(ax=["sorryAx"])]:
            self.assertEqual(p.validate(raw, self.wanted, 1)["ok"], [])

    def test_retry(self):
        raw = self.reply()
        with TemporaryDirectory(dir="/tmp") as folder:
            root = Path(folder)
            doc = dict(binding="first", **p.validate(raw, self.wanted, 1))
            name = "output-" + doc["output"]
            p.t.put(root, name, raw)
            self.assertEqual(
                p.verify_record(root, doc, "first", self.wanted, 1)["ok"], ["fixture"]
            )
            with self.assertRaises(ValueError):
                p.verify_record(root, doc, "reverse", self.wanted, 1)
            (root / name).write_bytes(self.reply("other"))
            with self.assertRaises(ValueError):
                p.verify_record(root, doc, "first", self.wanted, 1)
