"""Synthetic CPU check for the optional pilot loop, no corpus or GPU required."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from . import pilot_fit as pilot


class PilotTest(unittest.TestCase):
    def test_resume(self):
        torch = pilot.torch
        rows = [("x : Nat\n⊢ x = x", "rfl" if i % 2 else "exact rfl") for i in range(32)]
        self.assertEqual(4 * len(rows) // 64, 2)
        # The fast fixture uses the production loss and sampler but a small decoder.
        def small(arm, vocab):
            self.assertEqual(arm, "D8-42M")
            return pilot.tg.TacGen(len(vocab) + 4, d=64, h=1, ffn=64, L=1)

        saved = []
        events = []
        def ready():
            return True

        options = dict(split_digest="fixture", device="cpu", guard=ready,
                       save=lambda state: saved.append(deepcopy(state)),
                       progress=lambda *event: events.append(event))
        with patch.object(pilot, "Policy", small), patch.object(
                pilot.tg, "load", side_effect=AssertionError("unexpected loader")):
            self.assertEqual(pilot.fit(rows, **options), 2)
            self.assertEqual([s["step"] for s in saved], [1, 2])
            self.assertEqual(pilot.fit(rows, resume=saved[0], **options), 2)
            self.assertEqual([e[0] for e in events], [1, 2, 2])
            for name, weight in saved[1]["model"].items():
                torch.testing.assert_close(weight, saved[2]["model"][name])
            with self.assertRaises(ValueError):
                pilot.fit(rows, resume=saved[0], **dict(options, split_digest="other"))
            with self.assertRaises(RuntimeError):
                pilot.fit(rows, **dict(options, guard=lambda: False))


if __name__ == "__main__":
    unittest.main()
