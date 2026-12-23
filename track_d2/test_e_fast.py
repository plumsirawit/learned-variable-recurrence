"""Synthetic stale plan and diagnostic controls, consumer worktree on PYTHONPATH."""

from unittest import TestCase
from unittest.mock import patch

from . import fast_trial as ft


class TestFast(TestCase):
    def test_stale(self):
        project = "Demo"
        row = dict(
            project=project, token="v1", inventory="imports", source="bytes", path="x"
        )
        lib = (
            "root",
            {"x": {"source": "bytes"}},
            {"token": "v1", "matched_inventory": "imports"},
            "origin",
        )
        with patch.object(ft, "guard"), patch.object(
            ft.r, "GROUPS", [project]
        ), patch.object(ft.r, "library", return_value=lib):
            self.assertEqual(ft.setup([row]), {project: ("root", "origin")})
            for key in ("token", "inventory", "source"):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    ft.setup([{**row, key: "stale"}])

    def test_warning(self):
        payload = b"COMPLETE\n"
        full = ft.NOTE + payload
        self.assertEqual(ft.evidence(full, "Nyll", False), payload)
        self.assertEqual(ft.evidence(full, "Nyll", True), full)
        self.assertEqual(ft.evidence(full, "DifferentialGeometry", False), full)
        self.assertNotEqual(ft.evidence(ft.NOTE + full, "Nyll", False), payload)
        with self.assertRaises(ValueError):
            ft.evidence(b"noise" + full, "Nyll", False)
