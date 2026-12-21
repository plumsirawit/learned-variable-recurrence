import unittest
from .prefix_audit import signature


class Night(unittest.TestCase):
    def test_identity(self):
        def log(n, a="propext", pretty=None):
            return f"'{n}' depends on axioms: [{a}]\n{pretty or n}.{{u_1}} (x : Nat) : x = x\n"

        orig, fresh = (signature(log("X." + n), n) for n in ("a", "a_b"))
        self.assertEqual(orig[0], "pass")
        self.assertEqual(orig, fresh)
        self.assertNotEqual(orig, signature(log("X.a").replace("x = x", "x = 0"), "a"))
        self.assertEqual(signature(log("X.a", pretty="X.abc"), "a")[0], "missing_type")
        self.assertEqual(signature(log("X.a", "sorryAx"), "a")[0], "blocked_axiom")
        self.assertEqual(signature(log("X.ab"), "a")[0], "wrong_name")
        self.assertEqual(signature("", "a")[0], "missing_axioms")


class Scheduling(unittest.TestCase):
    def test_balanced(self):
        from .response_balance import per_rank, labels, ranks

        raw = [[[i, i, 64, 5 + i % 3] for i in range(j, j + 90)] for j in range(0, 360, 90)]
        schedule = per_rank(raw)
        self.assertEqual(schedule, per_rank(list(reversed(raw))))
        self.assertTrue(all(len(step) == 3 for step in schedule))
        self.assertEqual(
            sum(map(labels, raw)), sum(labels(part) for step in schedule for part in step)
        )
        self.assertEqual(ranks([5, 0, 5, 3]).tolist(), [2.5, 0.0, 2.5, 1.0])
        with self.assertRaises(ValueError):
            per_rank([[[1, 1, 16384, 4]]])


class Chain(unittest.TestCase):
    def test_gaps(self):
        from .transitions import BY, trace

        head = "theorem a : True :="
        row = dict(head=head, body=" by trivial", name="a", id="a")
        text = (head + row["body"]).encode()
        event = dict(
            name="a",
            start=len(text) - 7,
            end=len(text),
            kind="trivial",
            before="⊢ True",
            after="",
            out=[],
            axioms=[],
            **{"in": ["x"]},
        )
        root = dict(event, start=len(text) - 10, kind=BY)

        def verdict(*entries):
            return trace(text, 0, row, [root, *entries])[0]

        self.assertEqual(verdict(event), "chain")
        self.assertEqual(verdict(), "gap")
        self.assertEqual(verdict(dict(event, **{"in": ["z"]})), "gap")
        self.assertEqual(verdict(dict(event, after="no goals")), "filter")
        self.assertEqual(verdict(event, dict(event, after="⊢ False", out=["b"])), "ambiguous")
        self.assertEqual(verdict(dict(event, after="⊢ False", out=["b"])), "open")
        root["axioms"] = ["sorryAx"]
        self.assertEqual(verdict(event), "parent")


class Withdrawal(unittest.TestCase):
    def test_no_reuse(self):
        import json
        from .release import WITHDRAWN
        from .f2_data import REPORT

        notice = json.loads((REPORT.parent / "night/withdrawal.json").read_text())
        self.assertTrue(set(notice["images"] + list(notice["withdrawn"].values())) <= WITHDRAWN)
        self.assertEqual(len(notice["images"]), 7)
        self.assertFalse(notice["uses"])
