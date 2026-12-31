import gzip
from hashlib import sha256
from io import BytesIO
import json
import tarfile
from unittest import TestCase

from .trace_intake import _verify


class Intake(TestCase):
    path = "Mathlib/Fixture.lean"
    name = "Mathlib__Fixture.lean.json.gz"

    def packet(self, names=None, kind=tarfile.REGTYPE, extra=None, path=None, tail=b""):
        data = dict(file=path or self.path, n_lines=1, errors=1, tactics=[])
        payload = gzip.compress(json.dumps(data | (extra or {})).encode()) + tail
        sums = (sha256(payload).hexdigest() + "  " + self.name + "\n").encode()
        out = BytesIO()
        with tarfile.open(fileobj=out, mode="w:") as tar:
            for name in [self.name] if names is None else names:
                member = tarfile.TarInfo(name)
                member.size = len(payload)
                member.type = kind
                tar.addfile(member, BytesIO(payload))
        return out.getvalue(), sums

    def verify(self, archive, sums):
        return _verify(archive, sums, {self.path: "fixture"}, lambda: None)

    def test_no_grants(self):
        r = self.verify(*self.packet())
        self.assertEqual((r["files_with_errors"], r["modules"]), (1, 1))
        self.assertFalse(r["uses"] or r["training_authorization"] or r["admitted"])

    def test_bad_packet(self):
        a, s = self.packet()
        for args in (
            (a, s + s),
            (a + b"x", s),
            (a, b"0" * 64 + s[64:]),
            self.packet([]),
            self.packet([self.name, self.name]),
            self.packet(["../" + self.name]),
            self.packet(kind=tarfile.SYMTYPE),
            self.packet(path="wrong"),
            self.packet(extra={"split": "unknown"}),
            self.packet(tail=gzip.compress(b"extra")),
        ):
            with self.assertRaises(ValueError):
                self.verify(*args)

    def test_exact_row_layout(self):
        row = dict(
            file=self.path,
            decl_kind="theorem",
            decl="x",
            decl_line=1,
            line=1,
            col=16,
            tactic="rfl",
            goals="⊢ 1 = 1",
            used=[],
            first=True,
        )

        def packet(r):
            return self.packet(extra=dict(errors=0, tactics=[r]))

        self.assertEqual(self.verify(*packet(row))["raw_actions"], 1)
        for changed in (
            dict(row, file="wrong"),
            dict(row, line=True),
            dict(row, used="unexpected"),
            dict(row, score=True),
        ):
            with self.assertRaises(ValueError):
                self.verify(*packet(changed))

    def test_explicit_transport_directory(self):
        payload, sums = self.packet(names=["traces/" + self.name])
        sums = sums.replace(self.name.encode(), ("traces/" + self.name).encode())
        result = _verify(
            payload, sums, {self.path: "fixture"}, lambda: None, prefix="traces/"
        )
        self.assertEqual(result["modules"], 1)
        with self.assertRaises(ValueError):
            self.verify(payload, sums)
        for prefix in ("../", "traces/../", "other/", "/"):
            with self.assertRaises(ValueError):
                _verify(
                    payload, sums, {self.path: "fixture"}, lambda: None, prefix=prefix
                )
