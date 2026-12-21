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
            source_path("Mathlib/F.lean", math, roots, {"Mathlib/F.lean"}),
            root / "Mathlib/F.lean",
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


class DomainChecks(TestCase):
    def test_selected_binding_and_repeated_type(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from . import domain_replay as dr

        data = dict(
            staging="s",
            projection="p",
            batch="b",
            strict=[dict(evidence=dict(handle=u)) for u in ("a", "b")],
        )
        entry = dict(
            offer=dict(
                staging_sha256="s",
                projection_sha256="p",
                batch_id="b",
                source_revisions={dr.MATH: "r"},
            )
        )
        records = [dict(handle=k, structural="same") for k in ("a", "b")]
        with TemporaryDirectory() as d, patch.object(
            dr.screen_subset, "load"
        ) as load, patch.object(dr.digest_offer, "validate", return_value=records), patch.object(
            dr.ej, "match", return_value=({}, dict(origin=dr.MATH, revision="r"), {})
        ):
            p = Path(d)
            (p / "screen.jsonl.gz").write_bytes(b"")

            def take(handles):
                load.return_value = handles
                return list(dr.selected_rows(p, p, 9, entry, data, set()))

            ids = {u: digest(dict(handle=u)) for u in ("a", "b")}
            self.assertEqual(len(take({"b": ids["b"]})), 1)
            self.assertEqual(take({}), [])
            for bad in (dict(ids), {"a": "changed"}, {"c": "unknown"}):
                with self.assertRaises(ValueError):
                    take(bad)
