"""Synthetic fixtures only. No remote data, compiler, or benchmark needed."""

from unittest import TestCase
from pathlib import Path
from graphlib import TopologicalSorter, CycleError
from .project_build import artifacts, closed, dependencies


class ProjectBuildTest(TestCase):
    def test_import_graph(self):
        text = "module\npublic import Demo.Alpha\nimport all Demo.Beta\nimport Mathlib\n"
        self.assertEqual(dependencies("Demo", text), {"Demo/Alpha.lean", "Demo/Beta.lean"})
        self.assertIsNone(dependencies("Demo", text.removeprefix("module\n")))
        self.assertIsNone(dependencies("Demo", text + "\nimport Other.Bad\n"))

    def test_indirect_holds(self):
        self.assertEqual(
            closed(
                {"A": {"B"}, "B": {"C"}, "C": None, "D": set(), "E": {"missing"}, "F": {"D"}}
            ),
            {"D": [], "F": ["D"]},
        )
        with self.assertRaises(CycleError):
            TopologicalSorter(closed({"A": {"B"}, "B": {"A"}})).prepare()

    def test_risky_command(self):
        for op in (
            "axiom",
            "unsafe",
            "run_cmd",
            "#eval",
            "initialize",
            "macro",
            "syntax",
            "elab",
            "sorry",
        ):
            with self.subTest(op=op):
                self.assertIsNone(
                    dependencies("Demo", "module\nimport Mathlib\n" + op + " x\n")
                )

    def test_outputs(self):
        files = artifacts(Path("Demo/Alpha.olean"))
        self.assertEqual(
            files,
            {
                "Alpha.olean",
                "Alpha.olean.private",
                "Alpha.olean.server",
                "Alpha.ir",
                "Alpha.ir.sig",
            },
        )

    def test_no_root_notice_fallback_for_other_sources(self):
        from . import project_link as pl

        origin, revision, _ = pl.src.PROJECTS["DifferentialGeometry"]
        r = dict(
            origin=origin,
            revision=revision,
            project="DifferentialGeometry",
            license=pl.GEOMETRY_LICENSE,
            notice_sha256=pl.GEOMETRY_NOTICE,
            original_notice="fake",
        )
        for path in (
            "DifferentialGeometry/External/D.lean",
            "DifferentialGeometry/Analysis/External/D.lean",
            "DifferentialGeometry/Analysis/../D.lean",
            "DifferentialGeometry/Topology/D.lean",
        ):
            f = dict(upstream_path=path, attribution="fixture", notice="")
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    pl.native_geometry(None, r, path, f)
        with self.assertRaises(ValueError):
            pl.native_geometry(None, dict(r, revision="0" * 40), path, f)

    def test_multiline_dependency_and_inventory_conflicts(self):
        from . import project_audit as a
        from .project_sources import PREFIX
        self.assertEqual(
            a.additional_imports("public import\n  Demo.A\nimport all Demo.B\n", "Demo"),
            {"Demo/A.lean", "Demo/B.lean"},
        )
        with self.assertRaises(ValueError):
            a.targets([{"library_files": {PREFIX+"A.olean":h}} for h in ("a", "b")])

    def test_replay_module_binding(self):
        from unittest.mock import patch
        from . import project_replay as pr
        with patch.object(pr.eb, "command", return_value=[str(pr.rr.HARNESS_FILE), *pr.eb.FLAGS]):
            args = pr.command(None, None, "Nyll", "Nyll/Geometry/Example.lean")
            self.assertEqual(args[-1], "Nyll.Geometry.Example")
            for path in ["../A.lean", "MathFinLib/Probe.lean", "Nyll/Test.lean -x"]:
                with self.assertRaises(ValueError):
                    pr.command(None, None, "Nyll", path)

    def test_paired_receipts(self):
        from .project_receipts import same
        a = dict(lane="a", passed=1, submitted=1, files={"ok": 1}, receipt="x")
        b = dict(a, lane="b")
        same(a, b)
        for changed in (a, dict(b, receipt="y"), dict(b, passed=0)):
            with self.assertRaises(ValueError):
                same(a, changed)
        for attrs in (dict(passed=0),dict(files={"partial":1})):
            with self.assertRaises(ValueError):
                same(dict(a,**attrs), dict(b,**attrs))
