from pathlib import Path
from unittest import TestCase

from .evidence_join import source_path, archive, digest


class EvidenceChecks(TestCase):
    def test_frontier(self):
        root = Path.cwd()
        math = "leanprover-community/mathlib4"
        lean = "leanprover/lean4"
        roots = {math: root, lean: root}
        self.assertIsNone(source_path("Mathlib/F.lean", math, roots, set()))
        self.assertEqual(
            source_path("Mathlib/F.lean", math, roots, {"Mathlib/F.lean"}), root / "Mathlib/F.lean"
        )
        self.assertEqual(
            source_path("src/Std/Data/F.lean", lean, roots, set()),
            root / "src/lean/Std/Data/F.lean",
        )
        for bad in ["../no", "src/Init/../../no", "src/Unsupported/File.lean"]:
            with self.assertRaises(ValueError):
                source_path(bad, lean, roots, set())

    def test_unpinned_evidence(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as d:
            (Path(d) / "manifest.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                archive(Path(d), digest(["unrelated"]), "crosswalk.json.xz", 3)
