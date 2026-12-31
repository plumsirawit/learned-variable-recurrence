from unittest import TestCase
from .project_inventories import compare, SIDECARS


class InventoryTests(TestCase):
    def test_only_two_known_metadata_differences(self):
        module = ".lake/build/lib/lean/Mathlib/Test.olean"
        prefix = ".lake/packages/mathlib/"
        official = {**dict.fromkeys(SIDECARS, "a"), module: "b"}
        project = {**dict.fromkeys([prefix + k for k in SIDECARS], "c"), prefix + module: "b"}
        self.assertEqual(compare(project, official), 1)
        # Project output has its own root, distinct from the dependency.
        self.assertEqual(compare({**project, module: "local"}, official), 1)
        package = ".lake/packages/dependency/Example.olean"
        for change in ({prefix + module: "bad"}, {package: "b", prefix + package: "b"}):
            with self.assertRaises(ValueError):
                compare({**project, **change}, official)
        del project[prefix + module]
        with self.assertRaises(ValueError):
            compare(project, official)
