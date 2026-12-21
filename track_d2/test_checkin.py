import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from . import checkin as c


class CheckinTest(unittest.TestCase):
    def setUp(self):
        self.now = c.START + 3600
        self.s = dict(
            state="idle",
            direct=True,
            queued=False,
            turn="previous",
            status="completed",
            completed=self.now - 20,
        )
        self.q = dict(data=[dict(id="own", input=[dict(type="text", text="scheduled")])])
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        for key in ["STORE", "ROOT", "PROJECT"]:
            mock = patch.object(c, key, folder)
            mock.start()
            self.addCleanup(mock.stop)

    def test_decision(self):
        self.assertEqual(c.decision(self.s, self.now), "ready")
        for change in [
            dict(state="active"),
            dict(queued=True),
            dict(status="inProgress"),
            dict(direct=False),
            dict(status="failed"),
            dict(completed=self.now - 1),
            dict(state="systemError"),
            dict(status="interrupted"),
        ]:
            self.assertNotEqual(c.decision(dict(self.s, **change), self.now), "ready")
        self.assertEqual(c.decision(self.s, c.END - 600), "expired")
        self.assertEqual(c.decision(self.s, c.START - 1), "expired")
        self.assertFalse(c.permitted(c.END))
        self.assertTrue(c.permitted(self.now))
        (c.STORE / "STOP").touch()
        self.assertFalse(c.permitted(self.now))

    def test_exact_submission(self):
        def can(q=None, s=None, age=20):
            return c.safe_start(
                q or self.q, s or self.s, "previous", "own", "scheduled", self.now - age, self.now
            )

        self.assertTrue(can())
        self.assertFalse(can(age=10))
        self.assertFalse(can(age=c.TTL))
        for change in [
            dict(state="active"),
            dict(state="notLoaded"),
            dict(turn="new"),
            dict(direct=False),
        ]:
            self.assertFalse(can(s=dict(self.s, **change)))
        for q in [
            dict(data=[]),
            dict(data=self.q["data"] * 2),
            dict(self.q, nextCursor="more"),
            dict(data=[dict(self.q["data"][0], id="other")]),
            dict(data=[dict(id="own", input=[dict(type="text", text="other")])]),
        ]:
            self.assertFalse(can(q=q))

    def test_ack_expiry_and_replay(self):
        t = "test"
        with patch.dict(os.environ, CODEX_THREAD_ID=t), patch.object(
            c.time, "time", return_value=self.now
        ):
            for age in [1, c.TTL]:
                ticket = c.secrets.token_hex(12)
                c.write(c.STORE / (ticket + ".issued"), dict(time=self.now - age))
                with self.assertRaises(ValueError):
                    c.acknowledge("wrong", ticket)
                if age == 1:
                    c.acknowledge(t, ticket)
                    with self.assertRaises(FileExistsError):
                        c.acknowledge(t, ticket)
                else:
                    with self.assertRaises(ValueError):
                        c.acknowledge(t, ticket)

    @patch.object(c, "enqueue", return_value=(0, True, None))
    def test_false_success_stops(self, enqueue):
        clock = [self.now]

        def sleep(x):
            clock[0] += x

        with patch.object(c.time, "time", side_effect=lambda: clock[0]), patch.object(
            c.time, "sleep", side_effect=sleep
        ), patch.object(c, "read", return_value=self.s):
            self.assertFalse(c.dispatch("test", self.s, True))
        enqueue.assert_called_once()

    def test_cadence(self):
        clock = [self.now]
        calls = []

        def run(*args):
            calls.append(clock[0])
            return len(calls) < 3

        with patch.object(c.time, "time", side_effect=lambda: clock[0]), patch.object(
            c.time, "sleep", side_effect=lambda n: clock.__setitem__(0, clock[0] + n)
        ), patch.object(c, "dispatch", side_effect=run), patch.object(
            c, "read", return_value=self.s
        ):
            c.serve("test")
        self.assertEqual(calls, [self.now, self.now + 1800, self.now + 3600])
