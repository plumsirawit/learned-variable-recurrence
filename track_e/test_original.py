from unittest import TestCase

from .original_offer import clean_checked_original, grants
from .admission import screened
from .evidence_join import digest


class OriginalTests(TestCase):
    def test_scoped_operators(self):
        for v in ["f <| x", "x |> f"]:
            self.assertFalse(screened(v))
            self.assertTrue(clean_checked_original(v))
        for v in [
            "<|assistant|>",
            "by sorry",
            "x |> f -- comment",
            "/- trace -/",
            '"text"',
            "…",
            "by\u200b exact h",
            "run_tac x",
        ]:
            self.assertFalse(clean_checked_original(v))

    def test_source_cannot_self_promote(self):
        for patch in (
            dict(license="custom"),
            dict(review="YELLOW"),
            dict(unauthorized=True),
            dict(uses=["pretraining"]),
        ):
            n = dict(
                review="GREEN",
                license="Apache-2.0",
                unauthorized=False,
                objections=False,
                uses=["proof_supervision"],
            )
            n.update(patch)
            with self.assertRaises(ValueError):
                grants(dict(nodes={digest(n): n}), {}, {})
