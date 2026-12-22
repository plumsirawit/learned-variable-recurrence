"""Extract a typed mathematical suggestion only. Never run teacher text."""

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import re
from . import pilot
from .teacher import PANEL

OUTPUT = "8ffe30eb1e5cd2bd1cf5597b649a9a1b180315201b3d9508b0f07a51b8a509af"


def word(it, indices, depth=0):
    tok = next(it)
    if tok == "x":
        return tok
    if tok != "(" or depth >= 10:
        raise ValueError("word")
    op, i = next(it), next(it)
    if op not in ("f", "g") or i not in indices:
        raise ValueError("operator")
    inner = word(it, indices, depth + 1)
    if next(it) != ")":
        raise ValueError("close")
    return f"({op} {i} {inner})"


def suggestion(head, completion):
    indices = set(re.findall(r"\bi\d+\b", head))
    for line in completion.splitlines():
        m = re.fullmatch(r" *have [a-zA-Z0-9_]+ : r ([fgxi0-9 ()]+) := .*", line)
        if m is None:
            continue
        it = iter(m[1].replace("(", " ( ").replace(")", " ) ").split())
        try:
            a, b = word(it, indices), word(it, indices)
        except (ValueError, StopIteration):
            continue
        if next(it, None) is None and a != b and f": r {a} {b} :=" not in head:
            return f" by\n  have aux : r {a} {b} := by grind\n  grind"
    return None


def grade(job):
    head, proof = job
    if not proof:
        return "no_cut"
    status = pilot.replay(head, proof)
    if status == "ok":
        pilot.require(pilot.replay(head, proof) == "ok")
    return status


def run():
    pilot.guard()
    root = pilot.WORK
    pilot.require(
        pilot.sha(root / "greedy.json") == OUTPUT and pilot.sha(root / "panel.json") == PANEL
    )
    heads = json.loads((root / "panel.json").read_bytes())
    answers = json.loads((root / "greedy.json").read_bytes())["answers"]
    pilot.require(len(heads) == len(answers) == 8)

    # Candidate proof syntax limited to top-level have statements with a final closer.
    def incomplete(a):
        lines = [
            s.strip() for s in a.splitlines() if s.strip() and not s.strip().startswith("--")
        ]
        return (
            bool(lines)
            and lines[0].startswith("have ")
            and not any(
                s.startswith(("exact ", "apply ", "simpa ", "refine ")) or s == "grind"
                for s in lines
            )
        )

    pilot.require(all(incomplete(a) for a in answers))
    refs = {
        genhead: proof
        for k in pilot.gen.diagrams(4)
        if pilot.gen.split(k) == "train"
        for genhead, proof in [pilot.gen.render(k)]
    }
    pilot.require(set(heads[:4]) <= refs.keys() and refs.keys().isdisjoint(heads[4:]))
    trials = {
        kind: [
            (head, suggestion(head, answer))
            for head, answer in zip(heads[:4], texts, strict=True)
        ]
        for kind, texts in [
            ("teacher", answers[:4]),
            ("constructive", [refs[h] for h in heads[:4]]),
        ]
    }
    with ThreadPoolExecutor(4) as pool:
        outcomes = {kind: list(pool.map(grade, pairs)) for kind, pairs in trials.items()}
    print({k: dict(Counter(v)) for k, v in outcomes.items()})
    print(
        pilot.write(
            root / "repair.json",
            dict(
                panel=PANEL,
                output=OUTPUT,
                raw_accepted=0,
                outcomes=outcomes,
                trials=trials,
                uses=[],
                release=False,
                training_authorization=False,
            ),
        )
    )


if __name__ == "__main__":
    run()
