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
    def test_historical_receipts_preserved(self):
        import json
        from .release import HISTORICAL_HOLDS, WITHDRAWN
        from .f2_data import REPORT

        notice = json.loads((REPORT.parent / "night/withdrawal.json").read_text())
        self.assertTrue(set(notice["images"] + list(notice["withdrawn"].values())) <= HISTORICAL_HOLDS)
        self.assertFalse(set(notice["images"]) & WITHDRAWN)
        self.assertEqual(len(notice["images"]), 7)
        self.assertFalse(notice["uses"])


class ReleaseV3(unittest.TestCase):
    def test_sources(self):
        import json
        from .f2_data import REPORT
        from .release import HISTORICAL_HOLDS, WITHDRAWN

        d = REPORT.parent

        def get(name):
            return json.loads((d / "night" / (name + ".json")).read_bytes())

        g, v, s = get("green3"), get("verify3"), get("sources3")
        registry = json.loads((d / "lineage.json").read_bytes())
        curr = registry["datasets"]["direct_v3"]
        self.assertEqual(s["parents"] + sum(s["held"].values()), 56078)
        self.assertEqual(s["files"] + s["held_files"], 2900)
        self.assertEqual(s["held_files"], 58)
        self.assertEqual(g["rights"], curr["rights"])
        self.assertEqual(s["records"], g["records"])
        self.assertEqual(v["manifest"], curr["manifest"])
        self.assertEqual(get("staged3")["tokenizer"], g["tokenizer"])
        self.assertFalse(curr["training_authorization"])
        self.assertFalse(curr["trained"])
        self.assertTrue({s["direct"], v["manifest"], g["tokenizer"]} <= HISTORICAL_HOLDS)
        self.assertTrue(set(get("history_hold")["withdrawn"].values()) <= HISTORICAL_HOLDS)
        self.assertFalse({s["direct"], v["manifest"], g["tokenizer"]} & WITHDRAWN)
        self.assertEqual(curr["assessment"],"GREEN")
        self.assertFalse(curr["full_pack_portable"])
        self.assertEqual(curr["portable"]["ok"],14836)
        self.assertEqual(v["verified"]["labels"], 748131)

    def test_model_attribution(self):
        from .origin_screen import signals

        for label in [
            "Authors: A using Claude Code",
            "α_Codex_beta",
            "ＧＰＴ-5",
            "AI-assisted",
            "Harmonic",
            "Opus",
            "Gemini",
            "machine_generated",
        ]:
            self.assertTrue(signals(label))
        self.assertFalse(signals("theorem ordinary : True := by trivial"))


class Symbolic(unittest.TestCase):
    def test_pair(self):
        from .symbolic_report import outcome

        def check(src, axioms, target="type"):
            return dict(status="pass", source=src, signature=dict(axioms=axioms, target=target))

        a = check("a", [])
        b = check("b", [])
        self.assertEqual(outcome(dict(status="pass", checks=[a, b])), "type")
        alien = [check(n, ["alien"]) for n in ("a", "b")]
        for items in ([a], [a, a], [a, check("b", [], "other")], alien):
            with self.assertRaises(ValueError):
                outcome(dict(status="pass", checks=items))


class Typed(unittest.TestCase):
    def test_agreement(self):
        from .typed_census import consensus

        self.assertEqual(
            consensus("abcd", {"a": 0}, {"a": 1, "b": 1, "c": 1}, {"a": 1, "b": 1}),
            ({"b": 1}, {"a": "disagreement", "c": "unconfirmed", "d": "missing"}),
        )

    def test_premises(self):
        from .typed_census import overview

        ids = {
            "A": dict(module="M", role="dense"),
            "B": dict(module="N", role="sft"),
            "C": dict(module="N", role="sft"),
        }
        records = {
            "A": dict(name="a", stop=7, target="one", prior=[]),
            "B": dict(name="b", stop=1, target="one", prior=[["a", "M"], ["other", "P"]]),
            "C": dict(name="c", stop=3, target="two", prior=[["b", None]]),
        }
        stats, edges = overview(ids, records)
        self.assertEqual(edges, {"B": ["A"], "C": ["B"]})
        self.assertEqual(stats["shared_types"], 1)
        self.assertEqual(stats["distinct_types"], 2)
        self.assertEqual(stats["pairs"]["outside_confirmed_graph"], 1)
        self.assertEqual(stats["roles"]["sft"]["with_same_role"], 1)
        for dep in (["b", None], ["c", None], ["c", "N"]):
            records["B"]["prior"] = [dep]
            with self.assertRaises(ValueError):
                overview(ids, records)


class Imported(unittest.TestCase):
    def test_approved_types(self):
        from .import_pairs import edge
        from .release import stamp

        graph = {"s": dict(axioms=[]), "p": dict(axioms=["propext"], name="P.z", target=stamp([1]))}
        lookup = {("Module", "P.z"): "p"}

        def run(u="s", kind="signature", ty=1):
            return edge(u, ["P.z", "Module", kind, [ty]], graph, lookup)

        self.assertEqual(run(), "p")
        self.assertEqual(run(kind="theorem"), "p")
        self.assertIsNone(run(ty=2))
        with self.assertRaises(ValueError):
            run("p")
        with self.assertRaises(ValueError):
            run(kind="unsupported")
        graph["p"]["axioms"] = ["alien"]
        with self.assertRaises(ValueError):
            run()


class Drift(unittest.TestCase):
    def test_suffix(self):
        from .drift import compare

        def c(name, levels=None):
            return ["const", [[None, "Root"], name], levels or []]

        s, p = c("inst_main"), c("inst")
        self.assertEqual(compare(s, p), "suffix")
        self.assertEqual(compare(["app", s, s], ["app", p, p]), "suffix")
        self.assertEqual(compare(p, p), "same")
        self.assertEqual(compare(s, c("inst", [1])), "other")
        self.assertEqual(compare(["app", s, s], ["app", p, c("wrong")]), "other")
        self.assertEqual(compare(["str", "x_main"], ["str", "x"]), "other")


class ProofGate(unittest.TestCase):
    def test_decision(self):
        from .proof_gate import decision

        base = dict(name="a", parent="0" * 64, stop=30, target="type", axioms=[], prior=[])
        suffix = "_dTwo_" + "0" * 20
        new = dict(base, name="a" + suffix, stop=30 + len(suffix))
        check = dict(status="clean", decision="pass", signature=dict(axioms=[], target="type"))
        display = dict(
            outcome="pass", checks=[dict(check, source="orig"), dict(check, source="fresh")]
        )

        def result(item):
            return decision(base, display, None, dict(status="ok", found=[item]))

        self.assertEqual(result(new), "ok")
        self.assertEqual(result(base), "fresh_binding")
        self.assertEqual(result(dict(new, target="other")), "fresh_changed_target")
        self.assertEqual(result(dict(new, prior=[["x", None]])), "fresh_changed_prior")
        display["outcome"] = "error"
        with self.assertRaises(ValueError):
            result(new)


class ActionProjection(unittest.TestCase):
    def test_direct(self):
        from .projection import actions
        from .frontier import digest

        prompt = "theorem τ : True ∧ True :="
        body = " by constructor\n   all_goals trivial"
        text = (prompt + body).encode()
        pos = text.index(b"constructor")
        start = text.index(b"all_goals")
        a = dict(
            start=pos,
            end=pos + 11,
            incoming=[1],
            outgoing=[2, 3],
            before="private state",
            after="audit only",
            action="constructor",
        )
        b = dict(
            start=start,
            end=len(text),
            incoming=[2, 3],
            outgoing=[],
            before="audit only",
            after="",
            action="all_goals trivial",
        )
        uid = digest(prompt + body)

        def parse(*steps):
            return actions(prompt, body, dict(parent=uid, steps=steps))

        items = parse(a, b)
        self.assertEqual(items[0][2], prompt + " by ")
        self.assertEqual(items[1][2] + items[1][3], prompt + body)
        self.assertNotIn("audit", str(items))
        for invalid in (
            [a],
            [b],
            [a, dict(b, action="sorry")],
            [a, dict(b, start=start + 1)],
            [a, dict(b, incoming=[3])],
        ):
            with self.assertRaises(ValueError):
                parse(*invalid)


class SyntheticProtocol(unittest.TestCase):
    def test_fixture(self):
        from .eval_fixture import exercise

        report = exercise()
        self.assertFalse(report["approval"])
        self.assertFalse(report["real_uses"])
        self.assertEqual(sum(report["negatives"].values()), 49)
        self.assertEqual(report["boundaries"], 3)
        arms = report["synthetic_results"]
        for r in arms.values():
            self.assertEqual(r["cost"]["duplicate"], 512)
            self.assertEqual(r["cost"]["error"], 512)
            self.assertEqual(
                r["gains"] - r["losses"], r["successes"] - arms["symbolic"]["successes"]
            )


class WitnessTests(unittest.TestCase):
    def test_history(self):
        from .credit_history import changes

        h = "a" * 40
        log = (":" + h + "\0\nMathlib/A.lean\0").encode()
        self.assertEqual(changes(log, {"Mathlib/A.lean"}, set()), {h: ["Mathlib/A.lean"]})
        self.assertFalse(changes(log, set(), {h}))
        with self.assertRaises(ValueError):
            changes(log, {"Mathlib/Z.lean"}, set())

    def test_span(self):
        from .witness import span
        from .witness_review import offsets

        t = "theorem t : True := by trivial"
        for body in [t + "x", t + "\n  extra", t + "\n" + t, "x" + t]:
            self.assertIsNone(span(body, t))
        for prefix, valid in [
            ("/-\n/- text -/\n", False),
            ("/- nested /- text -/ -/\n", True),
            ('"text\n', False),
            ("-- ok\n", True),
        ]:
            raw = prefix + t
            self.assertEqual(raw.index(t) in offsets(raw), valid)
        prefix = "-- α\n"
        a, b = span(prefix + t, t)
        self.assertEqual((prefix + t).encode()[a:b], t.encode())


class CurrentRelease(unittest.TestCase):
    def test_v4(self):
        import json
        from .f2_data import REPORT
        from .policy_v4 import SOURCE_PIN, PACK_PIN
        from .release import WITHDRAWN

        root = REPORT.parent

        def get(n):
            return json.loads((root / "night" / (n + ".json")).read_bytes())

        g, s, v, a, c, h = map(
            get, ["green4", "sources4", "verify4", "views4", "view_check", "witnesses"]
        )
        d = json.loads((root / "lineage.json").read_bytes())["datasets"]
        self.assertEqual(d["direct_v4"]["manifest"], PACK_PIN)
        self.assertEqual(d["direct_v4"]["source_lineage"], SOURCE_PIN)
        self.assertEqual(g["rights"], d["direct_v4"]["rights"])
        self.assertEqual(g["records"], s["raw"])
        self.assertEqual(v["manifest"], PACK_PIN)
        self.assertEqual(s["parents"] + sum(s["excluded"].values()), h["parents"])
        self.assertEqual(sum(x["keys"] for x in s["coverage"].values()), s["parents"])
        self.assertEqual(sum(x["files"] for x in s["coverage"].values()), s["files"])
        self.assertFalse({s["direct"], g["tokenizer"], g["records"], v["manifest"]} & WITHDRAWN)
        self.assertEqual(a["source"], s["direct"])
        for k in ["proof", "action"]:
            r = d["view4_" + k]
            self.assertFalse(r["training_authorization"] or r["release_approved"] or r["trained"])
            self.assertEqual(r["tokenizer"], g["tokenizer"])
            self.assertEqual(r["manifest"], c["verified"][k]["manifest"])
            self.assertEqual(r["rights"], a["results"][k]["rights"])
        self.assertEqual(c["verified"]["proof"]["cost"]["labels"], v["verified"]["labels"])
        self.assertEqual(c["verified"]["action"]["cost"]["rows"], 5293)
