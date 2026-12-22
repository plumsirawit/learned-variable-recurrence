"""Synthetic checks only. Never use protected declarations or private input files here."""

from unittest import TestCase
import json
from . import definition_replay as replay
from .digest_offer import pin, encode


class DefinitionReplay(TestCase):
    def test_harness(self):
        self.assertEqual(pin(replay.HARNESS.read_bytes()), replay.ENGINE)

    def test_boundaries_and_scope(self):
        spans = [0, 4, 5, 11, 13, 15]
        ty, val = [0, "t"], [0, "v"]
        tasks = {
            "A": dict(
                spans=spans,
                structural=dict(type=pin(encode(ty)), value=pin(encode(val))),
                id="key",
                axioms=[],
            )
        }

        def check(mode="source", name="A", pos=spans, t=ty, v=val, ax=(), n=1):
            line = b"DEFINED " + json.dumps([name, pos, t, v, ax]).encode() + b"\n"
            return replay.compare(n * line + b"COMPLETE\n", mode, tasks)

        self.assertEqual(check(), ["key"])
        self.assertEqual(check(mode="owner", pos=[]), ["key"])
        for kwargs in (
            dict(pos=[]),
            dict(mode="owner"),
            dict(t=val),
            dict(v=ty),
            dict(ax=["sorryAx"]),
            dict(name="B"),
            dict(n=2),
            dict(mode="proof"),
        ):
            with self.assertRaises(ValueError):
                check(**kwargs)
