import json
import sqlite3
import unittest
from unittest.mock import patch

from . import production as q
from .residual import MENU, menu_ids
from .teacher_rank import render, PROGRAMS


def check(action=None, status="pass", target="abc"):
    sig = dict(target=target, axioms=[])
    return dict(
        action=action,
        status=status,
        checks=[dict(status=status, source=x, signature=sig) for x in ("a", "b")],
    )


class QueueTests(unittest.TestCase):
    def test_residual(self):
        x = dict(parent="u", reference=check(), attempts=[check(a, "rejected") for a in q.SAFE])
        self.assertEqual(q.disposition(x), "residual")
        x["attempts"][-1] = check(q.SAFE[-1], "timeout")
        self.assertEqual(q.disposition(x), "incomplete")
        x["attempts"][-1] = check(q.SAFE[-1])
        self.assertEqual(q.disposition(x), "verified_alternative")
        x["attempts"][-1] = check(q.SAFE[-1], target="other")
        with self.assertRaises(ValueError):
            q.disposition(x)

    def test_resume(self):
        db = sqlite3.connect(":memory:")
        spec = {"snapshot": "one"}
        self.assertEqual(q.prepare(db, spec), {})
        x = json.dumps(dict(parent="u", reference=check(status="timeout"), attempts=[]))
        db.execute("insert into done values(?,?,?,?)", ("u", x, "reference_hold", q.digest(x)))
        self.assertEqual(q.prepare(db, spec), {"u": "reference_hold"})
        with self.assertRaises(ValueError):
            q.prepare(db, {"snapshot": "two"})
        for column in ("checksum", "uid", "outcome"):
            db.execute(f"update done set {column}='corrupt'")
            with self.assertRaises(ValueError):
                q.prepare(db, spec)
            db.execute("delete from done")
            db.execute("insert into done values(?,?,?,?)", ("u", x, "reference_hold", q.digest(x)))

    @patch.object(q, "guard")
    @patch.object(q.isolated, "fixture")
    def test_worker_errors(self, fixture, guard):
        fixture.side_effect = RuntimeError("worker unavailable: libc++abi: failed to create thread")
        self.assertEqual(q.run_one(([], dict(id="u")))[1], "worker_hold")
        fixture.side_effect = RuntimeError("worker unavailable: bwrap: mount")
        with self.assertRaises(RuntimeError):
            q.run_one(([], dict(id="u")))

    def test_closed_interface(self):
        self.assertEqual(menu_ids("simp\n  aesop\n```"), [MENU.index("simp"), MENU.index("aesop")])
        for x in ("sorry", "simp --", "simp\n#eval 1", "simp\n" * 5, "exact bad", "simp\n  /-"):
            self.assertFalse(menu_ids(x))
        for bad in (True, -1, 16, "exact bad", None):
            with self.assertRaises(ValueError):
                render(bad)
        for i, p in enumerate(PROGRAMS):
            self.assertEqual(render(i), " by " + p)

    def test_audit_source_binding(self):
        from .alternative_audit import candidate
        from unittest.mock import Mock

        row = dict(
            name="abc",
            head="theorem abc : True :=",
            body=" by exact True.intro",
            line=1,
            id="a" * 64,
        )
        item = ([], row)
        trial = dict(parent=row["id"], reference=check(), attempts=[check(q.SAFE[0])])
        for a in (trial["reference"], trial["attempts"][0]):
            for i, c in enumerate(a["checks"]):
                text, name = q.isolated.prefix([], row, a["action"], bool(i), preserve=True)
                c["source"] = q.digest(text + "#check " + name + "\n")
        t = Mock()
        t.encode.return_value.ids = [1, 2]
        t.decode.return_value = " by " + q.SAFE[0]

        def run():
            s = json.dumps(trial)
            return candidate(row["id"], (s, "verified_alternative", q.digest(s)), item, t)

        self.assertTrue(run()["distinct"])
        trial["attempts"][0]["checks"][0]["source"] = "tampered"
        with self.assertRaises(ValueError):
            run()
