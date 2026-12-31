from unittest import TestCase
from .h9_surface import needs_operator_replay as pending


class ReplayOnly(TestCase):
    def test_operators(self):
        for goal, proof in [
            ("(f <| x) = f x", "rfl"),
            ("(x |> f) = f x", "rfl"),
            ("f x = f x", "by exact Eq.refl <| f x"),
        ]:
            prompt = "theorem t : " + goal + " := "
            self.assertTrue(pending("hold_pipe", prompt, proof))
            self.assertFalse(pending("hold_other", prompt, proof))

    def test_marker_and_unsafe(self):
        for body in [
            "sorry",
            "by admit",
            "by exact x -- explanation",
            '"text"',
            "x >| y",
            "<|assistant|>",
            "x |> y",
            "a\n |> z",
            "a <|tag",
        ]:
            self.assertFalse(pending("hold_pipe", "theorem t : f <| x := ", body))
        self.assertFalse(pending("hold_pipe", "theorem t : x = x := ", "rfl"))
