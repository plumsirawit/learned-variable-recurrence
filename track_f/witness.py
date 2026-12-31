"""F05. Root-free conjunctive queries with exact finite countermodels."""

from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, permutations, product
from collections import Counter
import os
from pathlib import Path
from tokenizers import Tokenizer
from . import pilot, construct

VERTICES = tuple(range(4))
EDGES = list(permutations(VERTICES, 2))


def image(edges, mapping):
    return tuple(sorted((mapping[u], mapping[v]) for u, v in edges))


def canonical(edges, n):
    return min(
        image(orientation, p)
        for p in permutations(range(n))
        for orientation in (edges, [(v, u) for u, v in edges])
    )


def sources():
    # Unique loopless four-vertex directed graph up to renaming and converse.
    # Requiring every cut to be crossed rules out disconnected extra premises.
    for m in (5, 6, 7):
        for edges in combinations(EDGES, m):
            if any(sum(v in edge for edge in edges) < 2 for v in VERTICES):
                continue
            if canonical(edges, 4) == edges:
                yield edges


def connected(edges):
    seen = {0}
    for _ in range(4):
        for u, v in edges:
            if u in seen or v in seen:
                seen.update((u, v))
    return len(seen) == 5


def covers(goal, source):
    # Check all 4^5 functions on the canonical source instance. A non-surjective
    # edge image would still witness the goal after removing an antecedent edge.
    base = set(source)
    valid = []
    for f in product(VERTICES, repeat=5):
        if all((f[u], f[v]) in base for u, v in goal):
            if set(image(goal, f)) != base:
                return []
            valid.append(f)
    return valid


def design():
    for source in sources():
        # All ways of splitting one vertex belong to the same family.
        family = "witness/" + pilot.pin(pilot.encode(source))
        if construct.split(family) != "train":
            yield family, None
            continue
        for v in VERTICES:
            incident = [i for i, e in enumerate(source) if v in e]
            goal = None
            for n in range(1, len(incident)):
                for block in combinations(incident[1:], n):
                    candidate = tuple(
                        sorted(
                            tuple(4 if x == v and i in block else x for x in edge)
                            for i, edge in enumerate(source)
                        )
                    )
                    if not connected(candidate):
                        continue
                    valid = covers(candidate, source)
                    if not valid:
                        continue
                    # Every endomorphism must be an automorphism. Otherwise
                    # the consequent can discard a proper subquery.
                    if any(
                        len(set(f)) < 5 and all((f[i], f[j]) in candidate for i, j in candidate)
                        for f in product(range(5), repeat=5)
                    ):
                        continue
                    goal = (source, candidate, min(valid))
                    break
                if goal:
                    break
            if goal:
                break
        yield family, goal or False


def render(family, diagram):
    pilot.require(construct.split(family) == "train")
    source, target, f = diagram
    pilot.require(
        family == "witness/" + pilot.pin(pilot.encode(source)) and f in covers(target, source)
    )

    def query(edges, n):
        variables = " ".join(f"x{i}" for i in range(n))
        facts = " ∧ ".join(f"R x{i} x{j}" for i, j in edges)
        return f"(∃ {variables} : α, {facts})"

    head = f"(α : Type) (R : α → α → Prop) :\n    {query(source,4)} →\n    {query(target,5)} :="
    args = [f"x{i}" for i in VERTICES] + [f"h{i}" for i in range(len(source))]
    use = [f"x{i}" for i in f] + [f"h{source.index((f[u],f[v]))}" for u, v in target]
    proof = " by\n  rintro ⟨" + ", ".join(args) + "⟩\n  exact ⟨" + ", ".join(use) + "⟩"
    return head, proof


def run():
    os.umask(0o077)
    pilot.guard()
    pilot.runtime()
    pilot.require(
        pilot.sha(pilot.BWRAP) == pilot.PIN and pilot.sha(pilot.VOCAB) == pilot.TOKENIZER
    )
    pilot.require(len(os.sched_getaffinity(0)) <= 4)
    ledger = [x.split("\t") for x in pilot.LEDGER.read_text().splitlines()[1:]]
    pilot.require(sum(float(x[3]) for x in ledger) + 480 < 90 * 3600)
    pilot.require(sum(float(x[3]) for x in ledger if x[1].startswith("track-f")) + 480 < 3600)
    family_map = dict(design())
    selected = [(k, d) for k, d in family_map.items() if d][:24]
    stats = Counter(
        reserve=sum(d is None for d in family_map.values()),
        no_minimal_query=sum(d is False for d in family_map.values()),
        eligible=len([d for d in family_map.values() if d]),
    )
    print(dict(stats), flush=True)
    pilot.require(selected)
    root = pilot.WORK / ("witness_" + pilot.sha(Path(__file__)))
    root.mkdir(exist_ok=True)
    spec = pilot.write(
        root / "plan.json",
        dict(
            families=family_map,
            code=pilot.sha(Path(__file__)),
            engine=pilot.sha(Path(pilot.__file__)),
            lean=pilot.sha(pilot.LEAN),
            vocab=pilot.TOKENIZER,
            credit="Codex original synthetic",
            teacher=None,
            uses=[],
            training_authorization=False,
            release=False,
        ),
    )

    def verify(pair):
        key, diag = pair
        head, proof = render(key, diag)
        path = root / (key.split("/")[1] + ".json")
        if path.exists():
            import json

            row = json.loads(path.read_bytes())
            pilot.require((row["head"], row["proof"], row["key"]) == (head, proof, key))
            return row
        outcomes = {}
        for tag, text in dict(reference=proof, **pilot.CONTROLS).items():
            status = pilot.replay(head, text)
            if status == "ok":
                pilot.require(pilot.replay(head, text) == "ok")
            outcomes[tag] = status
        row = dict(key=key, head=head, proof=proof, outcomes=outcomes)
        pilot.write(path, row)
        return row

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(verify, selected))
    pilot.guard()
    metrics = pilot.summary(rows, Tokenizer.from_file(str(pilot.VOCAB)))
    receipt = dict(
        plan=spec,
        summary=metrics,
        counts=stats,
        rows=pilot.pin(pilot.encode(rows)),
        uses=[],
        admitted=0,
    )
    print(pilot.write(root / "receipt.json", receipt), receipt)


if __name__ == "__main__":
    run()
