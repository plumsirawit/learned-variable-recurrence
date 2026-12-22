"""No project files or custody inputs needed."""

from unittest import TestCase
from . import native_build as build, native_sources as sources, native_wave as wave
from . import definition_surface as surface


class NativeTest(TestCase):
    def test_path(self):
        self.assertTrue(sources.allowed("Nyll", "Nyll/Original/A.lean"))
        for path in (
            "Nyll/../B.lean",
            "Nyll/External/A.lean",
            "Nyll/Other.lean/Bad.lean",
            "Nyll/Unsafe.sh",
            "Nyll//A.lean",
        ):
            self.assertFalse(sources.allowed("Nyll", path))
        self.assertFalse(
            sources.allowed("DifferentialGeometry", "DifferentialGeometry/Other/A.lean")
        )

    def test_pins(self):
        self.assertEqual(len({s[2] for s in wave.SCOPES}), 5)
        self.assertEqual(len({s[5] for s in wave.SCOPES}), 5)
        for kind, extra in [("logic", ()), ("geometry", wave.EXPANSION)]:
            with self.assertRaises(ValueError):
                wave.inventory(None, None, kind, expansion=extra)

    def test_require_ir(self):
        files = {
            "Demo/A" + ext: str(i)
            for i, ext in enumerate(
                (".olean", ".olean.private", ".olean.server", ".ir", ".ir.sig")
            )
        }
        self.assertEqual(len(build.targets("Demo/A.lean", files)), 5)
        for k in files:
            with self.assertRaises(KeyError):
                build.targets("Demo/A.lean", {a: b for a, b in files.items() if a != k})

    def test_signature(self):
        for modifier in ([], ["noncomputable"]):
            for kind in ("def", "abbrev"):
                tokens = modifier + [kind, "x", ":", "Nat"]
                v = dict(
                    signature_tokens=tokens,
                    parameter_type_tokens=tokens[-2:],
                    ranges=dict(header=[(i, i + 1) for i in range(len(tokens))]),
                )
                row = dict(name_start=len(modifier) + 1, name_end=len(modifier) + 2)
                surface.signature(v, row, 0)
                with self.assertRaises(ValueError):
                    surface.signature(v, dict(row, name_end=0), 0)
                with self.assertRaises(ValueError):
                    surface.signature(dict(v, signature_tokens=["unsafe"] + tokens[1:]), row, 0)

    def test_nested_assignment(self):
        body = b"let x := 1; x"
        tokens = [(0, 3), (4, 5), (6, 8), (9, 10), (10, 11), (12, 13)]
        self.assertEqual(
            surface.recover(body, 0, len(body), tokens), ["let", "x", ":=", "1", ";", "x"]
        )
        with self.assertRaises(ValueError):
            surface.recover(body, 0, len(body), tokens[:2] + tokens[3:])
