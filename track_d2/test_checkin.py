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

    def test_confirmed_reservation(self):
        from . import guard

        self.assertEqual(c.utc(guard.CUTOFF), "2026-12-31T23:00:00+00:00")
        self.assertEqual(c.END, guard.CUTOFF - 300)
        self.assertEqual((c.PERIOD, c.TTL), (1800, 300))
        self.assertIn("2026-12-31 23:55 Zurich", c.message("test", False))
        self.assertEqual(c.decision(self.s, c.END - 601), "ready")
        self.assertTrue(c.permitted(c.END - 1))
        with patch.object(guard.socket, "gethostname", return_value="zahedi"), patch.object(
            guard, "ROOT", c.STORE
        ), patch.object(guard.time, "time", side_effect=[c.END - 86400, c.END - 1, c.END]):
            guard.check()
            guard.check()
            with self.assertRaises(RuntimeError):
                guard.check()
        (c.STORE / "REVOKED").touch()
        self.assertFalse(c.permitted(c.END - 1))

    def test_renewal_handoff(self):
        clock = [self.now]
        prior = c.STORE / "armed.json"
        c.write(prior, dict(expiry=c.utc(c.END - 86400), period=1800))
        original = prior.read_bytes()
        due = self.now + 500
        with patch.object(c.time, "time", side_effect=lambda: clock[0]), patch.object(
            c.time, "sleep", side_effect=lambda n: clock.__setitem__(0, clock[0] + n)
        ), patch.object(c, "dispatch", return_value=False) as dispatch, patch.object(
            c, "read", return_value=self.s
        ):
            c.log("attempt")
            c.log("next", due=c.utc(due))
            with self.assertRaises(ValueError):
                c.serve("test", renew=True)
            c.log("confirmed")
            c.log("next", due=c.utc(due))
            for now in (due, c.END - 86400):
                with self.assertRaises(ValueError):
                    c.renewal_due(now)
            dispatch.assert_not_called()
            (c.STORE / "first.ack").touch()
            c.serve("test", renew=True)
            self.assertEqual(clock[0], due)
            dispatch.assert_called_once_with("test", self.s, False)
            self.assertEqual(prior.read_bytes(), original)
            with self.assertRaises(ValueError):
                c.serve("test", renew=True)

    def test_owner_recovery_after_failed_enqueue(self):
        tick = self.now - c.PERIOD - 60
        ticket = "a" * 24
        c.write(c.STORE / "renewed.json", dict(period=c.PERIOD, expiry=c.utc(c.END)))
        c.write(c.STORE / (ticket + ".issued"), dict(time=tick, previous="old"))
        (c.STORE / "earlier.ack").touch()
        c.log("attempt", ticket=ticket)
        c.log("cli_return", ticket=ticket, code=1)
        c.log("unconfirmed", ticket=ticket)
        now = [self.now]
        with patch.object(c.time, "time", side_effect=lambda: now[0]), patch.object(
            c.time, "sleep", side_effect=lambda n: now.__setitem__(0, now[0] + n)
        ), patch.object(c, "read") as read, patch.object(c, "dispatch", return_value=False) as send:
            read.return_value = self.s
            for when in (tick + c.TTL - 1, c.END - 600):
                with self.assertRaises(ValueError):
                    c.recovery_due("test", when)
            for state in [dict(self.s, queued=True), dict(self.s, turn="old")]:
                read.return_value = state
                with self.assertRaises(ValueError):
                    c.serve("test", recover=True)
            read.return_value = self.s
            extra = c.STORE / "other.issued"
            extra.touch()
            with self.assertRaises(ValueError):
                c.serve("test", recover=True)
            extra.with_suffix(".ack").touch()
            send.assert_not_called()
            c.serve("test", recover=True)
            self.assertEqual(now[0], tick + 2 * c.PERIOD)
            send.assert_called_once_with("test", self.s, False)
            with self.assertRaises(ValueError):
                c.serve("test", recover=True)
