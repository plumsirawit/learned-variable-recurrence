"""Matched domain controls and shorter alternatives, using generator data only."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
from tokenizers import Tokenizer
from . import construct, pilot

PLAN = "46567c3f9cb8accfdda1f5d1fb6af101345c3ca3ab3dd4e2dbd39fa541c99908"
ROWS = "3900507f8f739e277b3fb88aa6e39da19f684d9e5e45e3590ade224ca83665ab"


def shorten(key, proof):
    if key.startswith("adj/"):
        terms = [
            line.split(" := ")[1] for line in proof.splitlines() if line.startswith("  have ")
        ]
        term = terms[0]
        for next_term in terms[1:]:
            term = f"(trans {term} {next_term})"
        return " by\n  exact " + term
    # Compress repeated induction on independent transformation stages.
    return re.sub(
        r"    induction ys generalizing z with\n    \| nil => simp\n    \| cons x ys ih =>\n      simp only \[([^\]]+)\](?:\n      split <;> simp_all)?",
        lambda m: "    induction ys generalizing z <;> simp_all"
        + (" <;> split <;> simp_all" if "filter" in m[1] else ""),
        proof,
    )


def stronger(key):
    if key.startswith("adj/"):
        return [" by grind (gen := 12) (ematch := 12)", " by grind +splitImp (gen := 8)"]
    return [
        " by induction xs generalizing z <;> simp_all <;> split <;> simp_all",
        " by induction xs generalizing z <;> simp_all <;> grind",
    ]


def check(pair):
    head, proof = pair
    value = pilot.replay(head, proof)
    if value == "ok":
        pilot.require(pilot.replay(head, proof) == "ok")
    return value


def source():
    folder = pilot.WORK / PLAN
    rows = [
        json.loads((folder / f"row{i}.json").read_bytes())
        for i in range(48)
        if (folder / f"row{i}.json").exists()
    ]
    pilot.require(pilot.pin(pilot.encode(rows)) == ROWS and len(rows) == 34)
    for r in rows:
        pilot.require(r["split"] == "train" and r["outcomes"]["reference"] == "ok")
        pilot.require(construct.render(r["key"]) == (r["head"], r["proof"]))
    return rows


def windows(tokens, n=16):
    return [tuple(tokens[j : j + n]) for j in range(len(tokens) - n + 1)]


def run():
    pilot.guard()
    pilot.runtime()
    pilot.require(
        pilot.sha(pilot.VOCAB) == pilot.TOKENIZER and pilot.sha(pilot.BWRAP) == pilot.PIN
    )
    tok = Tokenizer.from_file(str(pilot.VOCAB))
    rows = source()
    trials = [[shorten(r["key"], r["proof"]), *stronger(r["key"])] for r in rows]
    pilot.require(
        pilot.sha(pilot.WORK / "controls.json")
        == "aa1de0e805c3c2a788c8ecc480022e27f4a49a7377c4a5f985f71c20e480baf0"
    )
    old = json.loads((pilot.WORK / "controls.json").read_bytes())
    cache = dict(
        zip(
            ((h, " by " + t) for h in old["heads"] for t in old["tactics"]),
            old["outcomes"],
            strict=True,
        )
    )
    jobs = [(r["head"], p) for r, ts in zip(rows, trials, strict=True) for p in ts]
    pending = [x for x in jobs if x not in cache]
    with ThreadPoolExecutor(4) as pool:
        cache.update(zip(pending, pool.map(check, pending), strict=True))
    outcomes = [cache[x] for x in jobs]
    results = []
    for j, r in enumerate(rows):
        alt, a, b = outcomes[3 * j : 3 * j + 3]
        solved = "ok" in (a, b, *(r["outcomes"][k] for k in pilot.CONTROLS))
        proof = trials[j][0] if alt == "ok" else r["proof"]
        results.append(dict(key=r["key"], solved=solved, status=[alt, a, b], proof=proof))
    summary = {}
    for g in ("adj", "fold"):
        data = [r for r in results if r["key"].startswith(g + "/")]
        hard = [r for r in data if not r["solved"]]
        raw = [tok.encode(r["proof"], add_special_tokens=False).ids for r in hard]
        grams = [w for tokens in raw for w in windows(tokens)]
        summary[g] = dict(
            retained=len(hard),
            answer=sum(map(len, raw)),
            unique16=len(set(grams)),
            all16=len(grams),
            status=[dict(Counter(r["status"][i] for r in data)) for i in range(3)],
        )
    pilot.guard()
    print(
        pilot.write(
            pilot.WORK / "compact.json",
            dict(
                parent=ROWS,
                results=results,
                summary=summary,
                uses=[],
                training_authorization=False,
                release=False,
            ),
        ),
        summary,
    )


if __name__ == "__main__":
    run()
