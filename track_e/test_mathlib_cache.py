from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock
from io import BytesIO

from . import mathlib_cache as m


class CacheTests(TestCase):
    def test_resume_and_fail_closed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = "1" * 16 + ".ltar"
            spec = dict(bytes=4, sha256=m.pin(b"test"))
            conn = Mock()
            guard = Mock()
            for status, raw in ((302, b"test"), (200, b"wrong"), (200, b"bad"), (200, b"xxxx")):
                response = BytesIO(raw)
                response.status = status
                conn.getresponse.return_value = response
                with self.assertRaises(ValueError):
                    m.fetch(root, name, spec, guard, conn)
                self.assertFalse((root / name).exists())
            response = BytesIO(b"test")
            response.status = 200
            conn.getresponse.return_value = response
            self.assertTrue(m.fetch(root, name, spec, guard, conn))
            conn.reset_mock()
            self.assertFalse(m.fetch(root, name, spec, guard, conn))
            with self.assertRaises(ValueError):
                m.fetch(root, name, dict(spec, sha256="0" * 64), guard, conn)
            with self.assertRaises(ValueError):
                m.fetch(root, "../" + name, spec, guard, conn)
            guard.side_effect = RuntimeError
            with self.assertRaises(RuntimeError):
                m.fetch(root, name, spec, guard, conn)
            conn.request.assert_not_called()

    def test_only_missing_cache_utility_is_acceptable(self):
        from .cache_unpack import compare

        actual = {"Mathlib.olean": "one"}
        expected = {**actual, **{f".lake/build/lib/lean/Cache/{i}": "two" for i in range(234)}}
        compare(actual, expected)
        for bad in ({}, {"Mathlib.olean": "other"}, {**actual, "unlisted": "three"}):
            with self.assertRaises(ValueError):
                compare(bad, expected)
        del expected[".lake/build/lib/lean/Cache/1"]
        expected[".lake/build/lib/lean/Other"] = "two"
        with self.assertRaises(ValueError):
            compare(actual, expected)
