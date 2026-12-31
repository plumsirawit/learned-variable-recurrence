from unittest import TestCase
from .economics_inventory import compare


class InventoryTests(TestCase):
    def test_mathlib_is_the_cache_root(self):
        cache = {".lake/build/lib/X.olean": "a", ".lake/packages/b/Y.olean": "b"}
        project = {
            ".lake/packages/mathlib/.lake/build/lib/X.olean": "a",
            ".lake/build/lib/X.olean": "local",
            ".lake/packages/b/Y.olean": "b",
        }
        self.assertEqual(compare(project, cache), 2)
        for key in cache:
            with self.assertRaises(ValueError):
                compare(project, {**cache, key: "changed"})
            with self.assertRaises(ValueError):
                compare(project, {k: v for k, v in cache.items() if k != key})
