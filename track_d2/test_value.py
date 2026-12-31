import unittest

from .bound_check import split
from .screen_calibrate import Index, trees, windows
from .screen_training import leaves


class ValueTests(unittest.TestCase):
    def test_nested(self):
        x = "theorem t : (let α : Nat :="
        z = " 1; α) = 1 :="
        y = " by rfl"
        self.assertEqual(split(x, z + y, len(z.encode())), (x + z, y))
        self.assertEqual(split(x + z, y, 0), (x + z, y))
        for off in [None, -1, 3, True, len(z.encode()) - 1, len((z + y).encode())]:
            with self.assertRaises(ValueError):
                split(x, z + y, off)
        for suffix in ["", " -- comment", " by sorry", ' "explanation"']:
            with self.assertRaises(ValueError):
                split(x, z + suffix, len(z.encode()))

    def test_ranges(self):
        raw = " β := by".encode()
        spans = [(4, 6), (1, 3), (1, 3), (1, 1), (7, 9)]
        self.assertEqual(leaves(raw, spans, 0, 6), ["β"])
        for bad in [[(1, 3)], [(4, 6)], [(1, 3), (2, 4), (4, 6)], [(1, 3), (4, 7)]]:
            with self.assertRaises(ValueError):
                leaves(raw, bad, 0, 6)

    def test_inverted(self):
        a = set(range(10))
        b = set(range(7))
        idx = Index([a, b, set()], 75)
        self.assertEqual(idx.lookup(a, True), {0: {"jaccard", "containment"}, 1: {"containment"}})
        self.assertFalse(idx.lookup(set(), True))
        self.assertEqual(windows(["x"]), {("x",)})
        self.assertNotEqual(
            trees([0, ["app", ["b", 0], ["n", 1]]]), trees([0, ["app", ["b", 0], ["n", 2]]])
        )

    def test_scope_and_reconciliation(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1] / "reports/track_d2"

        def read(name):
            return json.loads((root / "night" / (name + ".json")).read_bytes())

        j = json.loads((root / "lineage.json").read_bytes())
        i = j["datasets"]["syntax_v6"]
        r = read("syntax6")
        checks = read("syntax_verify")
        self.assertEqual(r["manifest"], checks["manifest"])
        self.assertEqual(i["manifest"], r["manifest"])
        self.assertEqual(
            set(i["parents"]), {j["datasets"][k]["manifest"] for k in ["direct_v5", "extension_v5"]}
        )
        for o in (i, r, checks):
            self.assertFalse(o["training_authorization"] or o["release_approved"])
        inv = read("joint")["inventory"]
        hist = read("response_audit")
        self.assertEqual(hist["bounds"], r["proof_gate"])
        n = hist["v3"]["affected"]["statement_labels"]
        self.assertEqual(n, inv["labels"] - checks["cursor"]["labels"])
        self.assertEqual(r["parent_count"] + sum(r["omitted"].values()), inv["parents"])
        self.assertEqual(
            checks["cursor"]["dense"],
            r["dense"]
            + r["channels"]["definition"]["records"]
            + r["channels"]["source"]["records"]
            - 1,
        )
        self.assertEqual(r["channels"]["whole"]["records"], inv["whole"])
        q = read("calibration")
        self.assertEqual(read("sample12")["split"], q["split"])
        self.assertEqual(q["source"], read("boundaries")["input"])
        self.assertEqual(q["protected_inputs"], 0)
        self.assertFalse(q["authorization"] or q["uses"])
        self.assertEqual(q["exhaustive_queries"], 100 + q["repeat_controls"]["structural"])
