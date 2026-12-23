"""Only local generated fixtures. No producer or training inputs."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from . import split_reader as r


def line(x):
    return (json.dumps(x, ensure_ascii=False) + "\n").encode()


def h(raw):
    return sha256(raw).hexdigest()


class SplitTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.rows = []
        self.refs = []
        for i in range(34):
            g = f"h{i} : True\n⊢ True"
            if i == 0:
                g = "a : " + "True → " * 190 + "True\n" + g
            t = f"exact h{i}"
            uid = r.identity(g, t)
            self.rows.append(dict(id=uid, goal=g, tactic=t))
            self.refs.append(
                dict(
                    id=uid,
                    family=uid,
                    declaration=uid,
                    file="b" * 64,
                    evidence="a" * 64,
                    chrono="at-or-before-pin",
                    **{"class": "A"},
                )
            )
        self.meta = dict(
            schema=r.SCHEMA,
            mathlib=r.BASE,
            goal_sep="\n",
            max_tactic_chars=192,
            recipe="c" * 64,
            count=34,
            classes=dict(A=34, B=0, C=0),
            split="train",
            eligibility="GREEN-F2-human-eval-v2",
        )

    def write(self):
        hashes = {}
        for name, rows in zip(r.FILES, (self.rows, self.refs), strict=True):
            data = b"".join(map(line, rows))
            (self.path / name).write_bytes(data)
            hashes[name] = h(data)
        raw = line(dict(self.meta, files=hashes))
        (self.path / "manifest.json").write_bytes(raw)
        return h(raw)

    def read(self, pin):
        return r.read(self.path, pin, check=lambda: None)

    def test_intact(self):
        pin = self.write()
        before = {p: p.read_bytes() for p in self.path.iterdir()}
        snap = self.read(pin)
        vocab, result = r.character_plan(snap, check=lambda: None)
        self.assertEqual(
            vocab,
            {
                c: i + 4
                for i, c in enumerate(
                    sorted(
                        c
                        for c in set("".join(g + t for g, t in snap.pairs))
                        if sum((g + t).count(c) for g, t in snap.pairs) >= 20
                    )
                )
            },
        )
        self.assertEqual(
            snap.pairs, tuple((row["goal"], row["tactic"]) for row in self.rows)
        )
        self.assertEqual(result["characters"]["truncated"], 1)
        self.assertEqual(
            result["characters"]["labels"], sum(len(t) + 1 for g, t in snap.pairs)
        )
        self.assertEqual(result["order"]["seeds"]["1"]["steps"], 2)
        self.assertEqual(result["order"]["seeds"]["2"]["dropped"], 8)
        self.assertEqual(before, {p: p.read_bytes() for p in self.path.iterdir()})

    def test_reject_drift(self):
        pin = self.write()
        with self.assertRaises(ValueError):
            self.read("0" * 64)
        (self.path / r.FILES[0]).write_bytes(
            (self.path / r.FILES[0]).read_bytes().replace(b'": ', b'":')
        )
        with self.assertRaises(ValueError):
            self.read(pin)

    def test_reject_envelope(self):
        for k, v in (
            ("split", "dev"),
            ("mathlib", "unknown"),
            ("goal_sep", "\n\n"),
            ("count", 33),
            ("classes", dict(A=33, B=1, C=0)),
            ("eligibility", "YELLOW"),
        ):
            before = self.meta[k]
            self.meta[k] = v
            with self.assertRaises(ValueError):
                self.read(self.write())
            self.meta[k] = before

    def test_reject_even_if_rehashed(self):
        for g, t in [
            ("⊢ True", "exact h0 -- comment"),
            ("⊢ True", "sorry"),
            ("⊢ True\n\n⊢ True", "trivial"),
            ("⊢ True", "exact h0 "),
            ("⊢ True", "x" * 193),
            ("type mismatch", "exact h0"),
        ]:
            uid = r.identity(g, t)
            self.rows[0] = dict(goal=g, tactic=t, id=uid)
            self.refs[0]["id"] = uid
            with self.assertRaises(ValueError):
                self.read(self.write())

    def test_reject_mixed_metadata(self):
        self.rows[0]["reasoning"] = "forbidden"
        with self.assertRaises(ValueError):
            self.read(self.write())
        self.rows[0].pop("reasoning")
        for k, v in (
            ("class", "?"),
            ("chrono", "unknown"),
            ("evidence", ""),
            ("id", "f" * 64),
            ("declaration", self.refs[1]["declaration"]),
        ):
            original = self.refs[0][k]
            self.refs[0][k] = v
            with self.assertRaises(ValueError):
                self.read(self.write())
            self.refs[0][k] = original
        self.refs[0] = self.refs[1]
        self.rows[0] = self.rows[1]
        with self.assertRaises(ValueError):
            self.read(self.write())
        self.refs.pop()
        with self.assertRaises(ValueError):
            self.read(self.write())

    def test_shared_goal_cannot_cross_families(self):
        self.rows[1]["goal"] = self.rows[0]["goal"]
        self.rows[1]["id"] = self.refs[1]["id"] = r.identity(
            self.rows[1]["goal"], self.rows[1]["tactic"]
        )
        with self.assertRaises(ValueError):
            self.read(self.write())

    def test_stop_and_extra_file(self):
        pin = self.write()

        def stop():
            raise RuntimeError("STOP")

        with self.assertRaises(RuntimeError):
            r.read(self.path, pin, check=stop)
        (self.path / "other").write_bytes(b"")
        with self.assertRaises(ValueError):
            self.read(pin)
