import json
from unittest import TestCase

from . import expansion as e


class ExpansionTests(TestCase):
    def test_screens(self):
        raw = (e.REPORTS / "deliveries78.json").read_bytes()
        self.assertEqual(e.pin(raw), e.DELIVERIES)
        reg = json.loads(raw)
        self.assertEqual(len(reg["deliveries"]), 10)
        self.assertFalse(reg["uses"] or reg["admitted"] or reg["training_authorization"])
        self.assertEqual(sum(v["size"] for v in reg["deliveries"].values()), 70865575)
        for packet, size, _ in e.SCOPES.values():
            self.assertLess(size, 64 << 20)
            self.assertEqual(reg["deliveries"][packet]["files"], 2)
        label, n, slot, register, _, grant, _ = e.EXPANSION
        self.assertEqual((n, slot), (27, 93))
        self.assertEqual(reg["deliveries"][grant]["files"], 8)
        screen = (e.REPORTS / "screening27.json").read_bytes()
        self.assertEqual(e.pin(screen), register)
        self.assertEqual(json.loads(screen)[label]["retained"], 140)
        screen = (e.REPORTS / "screening28.json").read_bytes()
        self.assertEqual(e.pin(screen), reg["screening28"])
        rows = json.loads(screen).values()
        self.assertEqual(sum(v["retained"] for v in rows), 620)
        self.assertEqual(sum(v["offer"]["distinct_structural"] for v in rows), 5693)
        self.assertEqual(sum(v["audit_families"] for v in rows), 553)

    def test_roots_and_arithmetic_hold(self):
        self.assertEqual(e.source_path("formal/X/Y.lean", False), "X/Y.lean")
        self.assertEqual(e.source_path("Foundation/A.lean", True), "Foundation/A.lean")
        for path in (
            "Foundation/Arith.lean",
            "Foundation/Arithmetic/B.lean",
            "Foundation/AlphaCentauri/A.lean",
            "formal/F.lean",
            "Foundation/../A.lean",
            "/Foundation/A.lean",
            "Foundation/A.olean",
        ):
            with self.assertRaises(ValueError):
                e.source_path(path, True)
        for path in ("formal/../A.lean", "Foundation/A.lean", "formal/A.lean.sh"):
            with self.assertRaises(ValueError):
                e.source_path(path, False)

    def test_distinct_parser_roles(self):
        from .expansion_smoke import frame

        packet, proofs, definitions = frame()
        request, src = packet.split(b"\0")
        self.assertEqual(set(proofs), {"alpha", "beta"})
        self.assertEqual(set(definitions), {"gamma"})
        self.assertEqual(len(request.splitlines()), 3)
        for start, a, b, value, stop in proofs.values():
            self.assertIn(src[start:a].split()[0], (b"theorem", b"lemma"))
            self.assertEqual(src[a:b], b":=")
            self.assertEqual(src[value:stop], b"by rfl")
        start, n, end, a, b, stop = definitions["gamma"]
        self.assertEqual(src[n:end], b"gamma")
        self.assertEqual(src[start:n], b"def ")
        self.assertEqual(src[a:b], b":=")
        self.assertEqual(src[b:stop], b" by rfl")
