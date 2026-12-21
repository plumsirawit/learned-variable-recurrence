"""Trusted synthetic checks on the pinned private executable. Never emit training data."""

from .transitions import extract, BUILD
from .frontier import digest


def check():
    def exercise(body, extra=""):
        start = "import Lean\n" + extra
        head = "theorem testD2 (p q : Prop) (x : p) (y : q) : q ∧ p :="
        row = dict(
            name="testD2", line=start.count("\n") + 1, head=head, body=body, id=digest(head + body)
        )
        return extract((0, start + head + body + "\n", [row]))

    body = " by\n  constructor\n  · exact y\n  · exact x"
    _, status, counts, chains = exercise(body)
    if status != "ok" or counts["chain"] != 1:
        raise ValueError("missing positive")
    steps = chains[0]["steps"]
    if [s["action"] for s in steps] != ["constructor", "· exact y", "· exact x"] or [
        len(s["outgoing"]) for s in steps
    ] != [2, 1, 0]:
        raise ValueError("focus drift")
    for b, extra in [
        (" by sorry", ""),
        (" by exact x", ""),
        (" by exact False.elim bad", "axiom bad : False\n"),
        (body, "theorem broken : False := by trivial\n"),
        (" by\n  -- private\n  exact ⟨y,x⟩", ""),
    ]:
        if exercise(b, extra)[3]:
            raise ValueError("bad control")
    print(dict(build=BUILD, positive_steps=3, negative=5, training=0))


if __name__ == "__main__":
    check()
