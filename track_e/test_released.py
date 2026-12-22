from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from . import released, release_assets


class ReleaseTests(TestCase):
    def test_mit_scope(self):
        origin = "siqiliu-tsinghua/tautology"
        rev, grant, v, archive, commit = released.SOURCES[origin]
        compiler = dict(
            release=archive,
            uses=[],
            version=f"Lean (version {v}, x86_64-unknown-linux-gnu, commit {commit}, Release)",
        )
        project = dict(library=released.LIBS["Tautology"], uses=[])
        entry = dict(
            origin=origin,
            revision=rev,
            project="Tautology",
            teacher=None,
            uses=[],
            license=grant,
            environment=[compiler, project],
        )
        path = "Tautology/Fixture.lean"
        file = dict(
            notice="",
            review="candidate",
            attribution="fixture",
            license="MIT",
            uses=[],
            upstream_path=path,
            sha256="a" * 64,
        )
        released.validate_origin(entry, path, file)
        for change in (
            dict(license="b" * 64),
            dict(project="PivotGray"),
            dict(teacher="unknown"),
            dict(environment=[dict(compiler, release="c" * 64), project]),
            dict(environment=[compiler, dict(project, library="d" * 64)]),
        ):
            with self.assertRaises(ValueError):
                released.validate_origin(dict(entry, **change), path, file)
        for change in (
            dict(attribution=""),
            dict(license="Apache-2.0"),
            dict(upstream_path="../x"),
        ):
            with self.assertRaises(ValueError):
                released.validate_origin(entry, path, dict(file, **change))

    def test_archive_restart_and_bounds(self):
        with TemporaryDirectory(dir="/tmp") as d, patch.dict(release_assets.SIZES, {"test": 4}):
            root = Path(d)
            pin = sha256(b"data").hexdigest()
            path = root / pin
            from .transport import put

            put(root, pin, b"data")
            self.assertEqual(
                release_assets.download(root, "test", pin, lambda: None), ("test", pin)
            )
            with self.assertRaises(ValueError):
                release_assets.verify(path, "test", "0" * 64, lambda: None)
            with self.assertRaises(ValueError):
                release_assets.verify(path, "4.30.0", pin, lambda: None)

    def test_excluded_external_paths(self):
        for path in ("../secret.lean", "x.sh", "/x.lean", "foo/../bar.lean"):
            with self.assertRaises(ValueError):
                released.fetch(None, "jamesyc/proofs", path, "b" * 64, lambda: None)
