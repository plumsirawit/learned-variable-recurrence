from collections import Counter
from unittest import TestCase
from unittest.mock import Mock, call

from .state_retry import recover


class Retry(TestCase):
    def setUp(self):
        self.lost = {"error": "Unknown proof state"}
        self.root = "⊢ True ∧ True"
        self.goals = ["case left\n⊢ True", "case right\n⊢ True"]
        self.repl = Mock(n_restarts=0)
        self.reply = dict(proofState=9, goals=self.goals)
        self.ok = dict(proofState=10, goals=self.goals[1:])
        self.repl.tactic.side_effect = [self.reply, self.ok]
        self.stats = Counter()
        self.fresh = Mock(return_value=(7, [self.root]))

    def attempt(self, **override):
        args = dict(
            fresh_prefix=self.fresh,
            root_goal=self.root,
            path=["constructor"],
            goal="\n".join(self.goals),
            tactic="trivial",
            room=lambda: True,
            counts=self.stats,
            response=self.lost,
        )
        return recover(self.repl, **(args | override))

    def test_same_candidate_after_reconstruction(self):
        self.assertEqual(self.attempt(), (9, self.ok))
        self.assertEqual(
            self.repl.tactic.call_args_list,
            [call(7, "constructor"), call(9, "trivial")],
        )
        self.assertEqual(
            self.stats,
            Counter(lost=1, rebuilds=1, replay_calls=1, retry_calls=1, retried=1),
        )

    def test_ordinary_error_or_timeout(self):
        for text in ("timeout", "failed", "Unknown proof state in tactic"):
            self.assertEqual(
                self.attempt(response={"error": text}), (None, {"error": text})
            )
        self.fresh.assert_not_called()

    def test_no_recursive_retry(self):
        self.repl.tactic.side_effect = [self.lost]
        self.assertEqual(self.attempt(path=[], goal=self.root), (None, self.lost))
        self.assertEqual(self.stats["unresolved"], 1)
        self.repl.tactic.assert_called_once_with(7, "trivial")

    def test_wrong_root_or_path(self):
        self.assertEqual(self.attempt(root_goal="⊢ True"), (None, self.lost))
        self.assertEqual(
            self.attempt(goal="\n".join(reversed(self.goals))), (None, self.lost)
        )
        self.repl.tactic.assert_called_once_with(7, "constructor")

    def test_restart_and_budget(self):
        def restart(*args):
            self.repl.n_restarts += 1
            return self.reply

        self.repl.tactic.side_effect = restart
        self.assertEqual(self.attempt(), (None, self.lost))
        self.assertEqual(
            self.attempt(room=Mock(side_effect=[True, False])), (None, self.lost)
        )
        self.assertEqual(self.stats["retry_calls"], 0)

    def test_bad_root_and_empty_reply(self):
        self.assertEqual(self.attempt(fresh_prefix=lambda: (7, [])), (None, self.lost))
        self.repl.tactic.side_effect = [self.reply, {}]
        self.assertEqual(self.attempt(), (None, self.lost))
        self.assertEqual(self.stats["unresolved"], 2)
