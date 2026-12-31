"""Synthetic dependency and admission checks. No external projects or compiler."""

from graphlib import CycleError
from time import monotonic
from unittest import TestCase
from .breadth_build import run_graph
from .breadth import INVENTORIES, SCOPES
from .geometry_definitions import OFFERS


class BreadthTests(TestCase):
    def test_closed_paths(self):
        graph = {"A": [], "B": ["A"], "C": ["B"], "D": [], "E": ["A", "D"], "F": ["D"]}
        called = []

        def worker(key):
            called.append(key)
            return "mismatch" if key == "A" else {"ok": key}

        ok, held = {}, {}
        self.assertTrue(run_graph(graph, worker, lambda: None, monotonic() + 15, ok, held))
        self.assertEqual(set(called), {"A", "D", "F"})
        self.assertEqual(set(ok), {"D", "F"})
        self.assertEqual(
            held, {"A": "mismatch", "B": "dependency", "C": "dependency", "E": "dependency"}
        )

    def test_stop(self):
        for graph in ({"A": []}, {"A": [], "B": ["A"]}):
            self.assertFalse(run_graph(graph, self.fail, lambda: None, 0, {}, {}))

            def stop():
                raise RuntimeError("stopped")

            with self.assertRaises(RuntimeError):
                run_graph(graph, self.fail, stop, monotonic() + 10, {}, {})
        with self.assertRaises(CycleError):
            run_graph({"A": ["B"], "B": ["A"]}, self.fail, lambda: None, 0, {}, {})

    def test_scope_sizes(self):
        self.assertEqual(sum(v[1] for v in OFFERS.values()), 1164)
        self.assertEqual([x[2] for x in SCOPES], [86, 87])
        self.assertEqual(len({x[4] for x in SCOPES} | {x[5] for x in SCOPES}), 4)
        self.assertTrue(all(0 < v[1] <= 64 << 20 for v in INVENTORIES.values()))

    def test_metadata_exception_is_narrow(self):
        from .composite_intake import sidecars

        baseline = {"A.olean": "a", "A.olean.hash": "b"}
        sidecars(baseline, {"A.olean": "a", "A.olean.hash": "c"}, 1)
        for other in (
            {"A.olean": "x", "A.olean.hash": "b"},
            {"A.olean": "a"},
            {"A.olean": "a", "A.olean.hash": "b"},
        ):
            with self.assertRaises(ValueError):
                sidecars(baseline, other, 1)

    def test_screening26_grants(self):
        import json
        from pathlib import Path
        from . import breadth_grants as g

        root = Path(__file__).resolve().parents[1] / "reports/track_e"
        screen = (root / "screening26.json").read_bytes()
        self.assertEqual(g.pin(screen), g.REGISTER)
        self.assertEqual(g.pin((root / "composite75.json").read_bytes()), g.INVENTORY)
        grants = json.loads((root / "grants75.json").read_bytes())
        self.assertEqual(grants.keys(), g.GRANTS.keys())
        self.assertEqual(len({h for i, h in g.GRANTS.values()}), len(grants))
        self.assertEqual(len({i for i, h in g.GRANTS.values()}), len(grants))
        for label, d in grants.items():
            entry = json.loads(screen)[label]
            self.assertEqual(d["register"], g.REGISTER)
            self.assertEqual(d["transport"], g.GRANTS[label][1])
            self.assertEqual(d["subset"], entry["subset"])
            self.assertEqual(d["selected"], entry["retained"])
            self.assertEqual(len(set(d["manifests"].values())), 2)
            self.assertEqual(d["admitted"], 0)
            self.assertFalse(d["uses"] or d["release"] or d["training_authorization"])
