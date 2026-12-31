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

    def test_released_pins_require_exact_separate_contract(self):
        from . import wire
        from .test_intake import fixture

        with TemporaryDirectory() as temp:
            root, offer, _ = fixture(Path(temp))
            m = wire.parse((root / "manifest.json").read_bytes())
        pair = [{"release": "a" * 64}, {"library": "b" * 64}]
        m["environment_pins"] = {"environment-v1-" + wire.identity(pair): pair}
        raw = wire.canonical(m) + b"\n"
        offer["sha256"] = wire.digest(raw)
        self.assertEqual(wire.released_manifest(raw, offer, pair), m)
        with self.assertRaises(wire.Reject):
            wire.manifest(raw, offer)
        for other in (pair[::-1], pair[:1], [pair[0], {"library": "c" * 64}]):
            with self.assertRaises(wire.Reject):
                wire.released_manifest(raw, offer, other)

    def test_checker_requires_type_name_span_and_axioms(self):
        from . import released_replay as replay
        from .digest_offer import encode

        span = [0, 20, 22, 23, 34]
        expected = [0, ["sort", "zero"]]
        row = (span, "probe", replay.e.ej.digest(expected), [], "synthetic")
        def stream(*args):
            return b"CHECKED " + encode(list(args)) + b"\nCOMPLETE\n"

        valid = stream(span, "probe", expected, [])
        self.assertEqual(replay.compare(valid, {34: row}), ["synthetic"])
        for bad in (stream(span, "other", expected, []),
                    stream([1, *span[1:]], "probe", expected, []),
                    stream(span, "probe", [0, []], []),
                    stream(span, "probe", expected, ["sorryAx"])):
            self.assertEqual(replay.compare(bad, {34: row}), [])
        with self.assertRaises(ValueError):
            replay.compare(valid + valid, {34: row})

    def test_explicit_all_imports(self):
        from .released_replay import imports

        source = "import all Example.A\npublic import Example.B\npublic import all Example.C\n"
        self.assertEqual(imports(source), ["Example.A", "Example.B", "Example.C"])

    def test_library_pin_is_scoped(self):
        from .release_wave import COHORTS
        spec = COHORTS["tautvolume"]
        self.assertNotEqual(spec[-1], released.LIBS[spec[-2]])
        self.assertEqual(COHORTS["tautexp"][-1], released.LIBS["Tautology"])

    def test_recovery_excludes_transitive_dependents(self):
        from .recover_wave import independent, pin, encode
        modules = {k: (None, None, v) for k, v in {
            "bad": [], "first": ["bad"], "other": [], "last": ["first", "other"]
        }.items()}
        self.assertEqual(independent(modules, pin(encode("bad"))), {"other"})
        with self.assertRaises(ValueError):
            independent(modules, pin(encode("missing")))

    def test_project_options_isolated(self):
        from .released_replay import compiler_options
        self.assertEqual(compiler_options("Tautology", True), [])
        self.assertEqual(compiler_options("BHPT", False), [])
        args = compiler_options("BHPT", True)
        self.assertIn("-Dbackward.privateInPublic=true", args)
        self.assertIn("-DwarningAsError=true", args)

    def test_parser_bytes(self):
        from .definition_surface import recover
        raw = "α + x".encode()
        self.assertEqual(recover(raw, 0, 6, [(0, 2), (3, 4), (5, 6)]), ["α", "+", "x"])
        for bad in [[(0, 2), (5, 6)], [(0, 3), (2, 6)], [(0, 7)], [(-1, 6)]]:
            with self.assertRaises(ValueError):
                recover(raw, 0, len(raw), bad)
