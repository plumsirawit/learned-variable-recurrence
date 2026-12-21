from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

from . import shards

CFG = dict(roles=["source", "whole"], fixture=True)
PINS = ["a", "b"]


def blocks(i, offset):
    for n in range(offset, 5):
        rows = []
        for j in range(n * 4, n * 4 + 4):
            raw = (i * 19 + j).to_bytes(2, "little") * 5
            rows.append(("source", sha256(raw).digest(), raw, 0))
        yield n + 1, rows


def crash(root):
    left = 3

    def interrupt():
        nonlocal left
        left -= 1
        if not left:
            os._exit(19)

    shards.append(root, CFG, PINS, blocks, after_publish=interrupt)


class Streaming(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "build"
        self.other = Path(tmp.name) / "copy"

    def test_incremental_restart(self):
        first, _ = shards.append(self.root, CFG, PINS[:1], blocks)
        pin, m = shards.append(self.root, CFG, PINS, blocks)
        self.assertEqual(m["totals"][1]["source"]["duplicates"], 1)
        self.assertEqual(len(list(shards.read(self.root, first, "source"))), 20)
        self.assertEqual(shards.append(self.root, CFG, PINS, blocks)[0], pin)
        for bad in (["a"], ["b", "a"], ["a", "c"]):
            with self.assertRaises(ValueError):
                shards.append(self.root, CFG, bad, blocks)
        with self.assertRaises(ValueError):
            shards.append(self.root, dict(CFG, vocab=1), PINS, blocks)
        script = "from track_d2.test_shards import crash,Path,sys; crash(Path(sys.argv[1]))"
        p = subprocess.run([sys.executable, "-c", script, str(self.other)])
        self.assertEqual(p.returncode, 19)
        starts = []

        def resume(i, offset):
            starts.append((i, offset))
            return blocks(i, offset)

        self.assertEqual(shards.append(self.other, CFG, PINS, resume)[0], pin)
        self.assertEqual(starts, [(0, 2), (1, 0)])

    def test_read_resume(self):
        pin, m = shards.append(self.root, CFG, PINS, blocks)
        seen = set()
        for rank in range(3):

            def stream(cur=None):
                return list(shards.read(self.root, pin, "source", rank, 3, cur))

            full = stream()
            for n, (cur, data, _) in enumerate(full):
                self.assertNotIn(data, seen)
                seen.add(data)
                self.assertEqual(stream(json.loads(json.dumps(cur))), full[n + 1 :])
            for bad in (
                [pin, "source", rank, 4, 0, 0],
                [pin, "source", rank, 3, 0, 100],
                ["?", "source", rank, 3, 0, 0],
            ):
                with self.assertRaises(ValueError):
                    stream(bad)
        self.assertEqual(len(seen), 39)
        self.assertEqual(list(shards.read(self.root, pin, "whole")), [])
        (self.root / m["chunks"][0][2]).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            next(shards.read(self.root, pin, "source"))
        with self.assertRaises(ValueError):
            shards.append(self.root, CFG, PINS, blocks)

    def test_rollback_bad_mask(self):
        def invalid(i, pos):
            yield 1, [("whole", bytes(32), bytes(6), 0)]

        with self.assertRaises(ValueError):
            shards.append(self.root, CFG, PINS, invalid)
        self.assertEqual(
            shards.append(self.root, CFG, PINS, blocks),
            shards.append(self.other, CFG, PINS, blocks),
        )


class ObjectiveScope(unittest.TestCase):
    def test_independent_grants(self):
        from .study_views import project

        def paired(i, pos):
            if not pos:
                kind = "whole" if i else "source"
                yield 1, [(kind, bytes(32), bytes(10), 3 if i else 0)]

        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "independent"
            pin, doc = shards.append(
                root, dict(CFG, separate_views=True, training=False, release=False), PINS, paired
            )
            a = project(doc, pin, "source", [0])
            b = project(doc, pin, "whole", [1])
            ka, kb = (shards.put(root, shards.encode(v)) for v in (a, b))
            row = next(shards.read(root, ka, "source"))
            self.assertEqual(row[2], 0)
            self.assertEqual(next(shards.read(root, kb, "whole"))[2], 3)
            with self.assertRaises(ValueError):
                next(shards.read(root, ka, "whole"))
            with self.assertRaises(ValueError):
                next(shards.read(root, kb, "whole", cursor=row[0]))
            _, single = shards.append(Path(d) / "default", CFG, PINS, paired)
            self.assertEqual(single["totals"][1]["whole"]["duplicates"], 1)
