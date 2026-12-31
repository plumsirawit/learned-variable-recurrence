from pathlib import Path
from unittest import TestCase

from . import replay_cache as cache


class ReplayCacheTests(TestCase):
    def setUp(self):
        self.a, self.b = ("Example", "A.lean"), ("Example", "B.lean")
        self.modules = {
            self.a: (Path("first"), "v1", []),
            self.b: (Path("second"), "v1", [self.a]),
        }
        self.inventory = {
            self.a: dict(source="first", status="ok"),
            self.b: dict(source="second", status="ok"),
        }

    def test_only_closed_verified_sets(self):
        self.assertEqual(cache.reusable(self.modules, self.inventory), {self.a, self.b})
        for field, value in [("status", "blocked"), ("source", "different")]:
            altered = {**self.inventory, self.a: {**self.inventory[self.a], field: value}}
            with self.assertRaises(ValueError):
                cache.reusable(self.modules, altered)
        self.assertEqual(cache.reusable(self.modules, {self.a: self.inventory[self.a]}), {self.a})

    def test_plan_commits_dependencies_compiler_and_source(self):
        expected = cache.plan(self.modules)
        self.assertEqual(cache.plan(dict(reversed(self.modules.items()))), expected)
        for value in [
            (Path("second"), "v1", []),
            (Path("second"), "v2", [self.a]),
            (Path("changed"), "v1", [self.a]),
        ]:
            self.assertNotEqual(cache.plan({**self.modules, self.b: value}), expected)

    def test_checker_lookup_is_independent_of_receipt_order(self):
        source = cache.pin(Path(cache.n.__file__).read_bytes())
        observed = {cache.pin(cache.encode([cache.REPLAY, source, lane])) for lane in "ab"}
        self.assertEqual(observed, set(dict(cache.prior.CHECKS)))
