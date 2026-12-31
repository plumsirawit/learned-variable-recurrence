import json
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from collections import Counter
from .custody.compare import Index, dispositions
from .custody.features import h, features, sealed
from .screen_calibrate import trees, windows, routes


class Custody(TestCase):
    def test_calibration_equivalence(self):
        ty = [0, ["app", ["const", [None, "True"], []], ["b", 0]]]
        self.assertEqual(
            h([0, ty[1][1]]), "3b715ac1f9c94757785a4a071a4e132f39020a804c09fe82d1e61651b0ee8bbb"
        )
        t = list("λabcdef")
        f = features(t, ty)
        self.assertEqual(set(f["surface"][1]), {h(x) for x in windows(t)})
        self.assertEqual(set(f["type"][1]), trees(ty))
        self.assertNotEqual(sealed(bytes(32), f), sealed(bytes([1]) * 32, f))
        self.assertNotIn(h(t), json.dumps(sealed(bytes(32), f)))
        self.assertEqual(features(["a\u0301"], None), features(["á"], None))

    def test_graph(self):
        from .custody.features import graph_features

        nodes = [
            ["const", [None, "F"], []],
            ["b", 0],
            ["app", 0, 1],
            ["let", 0, 2, 2, False],
            ["proj", [None, "X"], 1, 3],
            ["forall", "explicit", 0, 4],
        ]
        app = ["app", nodes[0], nodes[1]]
        let = ["let", nodes[0], app, app, False]
        full = [1, ["forall", "explicit", nodes[0], ["proj", [None, "X"], 1, let]]]
        self.assertEqual(graph_features([1, 5, nodes]), features(None, full)["type"])
        for i in range(6, 16):
            nodes.append(["app", i - 1, i - 1])
            full[1] = ["app", full[1], full[1]]
        self.assertEqual(graph_features([1, 15, nodes]), features(None, full)["type"])

    def test_hold_propagation(self):
        rows = [
            dict(role=k, family=g)
            for g, k in [
                (0, "context_only"),
                (0, "proof_supervision"),
                (1, "proof_supervision"),
                (2, "proof_supervision"),
            ]
        ]
        flags = [Counter(surface=2), Counter(), Counter(type=4), Counter()]
        self.assertEqual(
            dispositions(rows, flags), ["context", "hold", "target_overlap", "screen_negative"]
        )

    def test_exact_sparse_intersection(self):
        rng = random.Random(329)
        rows = [set(rng.sample(range(100), rng.randrange(25))) for _ in range(150)]
        rows.extend([set(range(7)), set(range(9)), set(range(10)), set()])
        with TemporaryDirectory() as tmp:
            so = Path(tmp) / "overlap.so"
            subprocess.run(
                [
                    "g++",
                    "-std=c++17",
                    "-fPIC",
                    "-shared",
                    str(Path(__file__).with_name("custody") / "overlap.cpp"),
                    "-o",
                    str(so),
                ],
                check=True,
            )
            for t in (70, 75):
                idx = Index(rows, t, so)
                idx.sample(list(range(len(rows))))
                for q in [*rows, set(range(999)), set(range(10, 22)), set(range(6))]:
                    expected = {}
                    for i, b in enumerate(rows):
                        flags = routes(len(q & b), len(q), len(b), t)
                        if flags:
                            expected[i] = int("jaccard" in flags) + 2 * int("containment" in flags)
                    self.assertEqual(idx.query(q), expected)
