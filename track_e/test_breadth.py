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
