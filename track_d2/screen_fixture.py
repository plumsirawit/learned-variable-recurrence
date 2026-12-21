"""Closed synthetic contamination rehearsal. No benchmark reader, key material or admission API."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re
import unicodedata


@dataclass(frozen=True)
class Mock:
    # In production the custodian would use parsed Lean tokens and typed expressions.
    statement: str
    expr: str
    work: str
    family: str
    env: str = "mock-context-a"
    dependencies: tuple = ()


def key(tokens):
    return sha256(json.dumps(tokens, ensure_ascii=False, separators=(",", ":")).encode()).digest()


def tokens(text):
    # Only the miniature synthetic grammar. Never parse general Lean with a regex.
    if not text or not re.fullmatch(r"[\w\s()≤+*:=]+", text):
        raise ValueError("fixture grammar")
    return tuple(re.findall(r"\w+|[^\w\s]", unicodedata.normalize("NFC", text)))


def windows(parts):
    n = min(4, len(parts))
    return {parts[i : i + n] for i in range(len(parts) - n + 1)}


def complete(r):
    return all(
        isinstance(s, str) and s.startswith("mock-") and len(s) > 5
        for s in (r.work, r.family, r.expr, r.env, *r.dependencies)
    )


class Index:
    def __init__(self, rows):
        self.exact = set()
        self.struct = set()
        self.works = set()
        self.families = set()
        self.postings = defaultdict(list)
        self.sizes = []
        if not rows:
            raise ValueError("index")
        for i, r in enumerate(rows):
            if not complete(r):
                raise ValueError("missing reference")
            stream = tokens(r.statement)
            self.exact.add(key(stream))
            self.struct.add(key((r.env, r.expr)))
            self.works.add(r.work)
            self.families.add(r.family)
            group = windows(stream)
            self.sizes.append(len(group))
            for w in group:
                self.postings[w].append(i)

    def triage(self, r):
        if not complete(r):
            return "hold_missing"
        if r.work in self.works:
            return "exclude_source"
        if key((r.env, r.expr)) in self.struct:
            return "exclude_equivalent"
        if r.family in self.families or set(r.dependencies) & self.works:
            return "review_lineage"
        try:
            stream = tokens(r.statement)
        except ValueError:
            return "hold_parse"
        if key(stream) in self.exact:
            return "review_surface"
        g = windows(stream)
        hits = Counter(i for w in g for i in self.postings.get(w, ()))
        for i, h in hits.items():
            small = min(len(g), self.sizes[i])
            # Triage parameters only. No automatic rejection of mathematical similarity.
            if 100 * h >= 55 * (len(g) + self.sizes[i] - h) or (
                small >= 6 and 100 * h >= 80 * small
            ):
                return "review_near"
        return "audit_pool"


def rehearsal():
    a = Mock(
        "(x : Nat) (y : Nat) (z : Nat) : x + y + z = z + (y + x)",
        "mock-add",
        "mock-problem",
        "mock-family",
    )
    index = Index([a])
    fresh = replace(a, expr="mock-other", work="mock-other", family="mock-other")
    cases = [
        (replace(a, statement="changed"), "exclude_source"),
        (
            replace(fresh, expr=a.expr, statement=a.statement.replace("x", "s")),
            "exclude_equivalent",
        ),
        (replace(fresh, env="mock-else", statement="  " + a.statement + "  "), "review_surface"),
        (replace(fresh, statement=a.statement.replace("= z", "≤ z")), "review_near"),
        (replace(fresh, statement="(m : Nat) " + a.statement), "review_near"),
        (replace(fresh, family=a.family, statement="True"), "review_lineage"),
        (replace(fresh, dependencies=(a.work,), statement="True"), "review_lineage"),
        (replace(fresh, statement="(n : Nat) : n + 0 = n"), "audit_pool"),
        (replace(fresh, statement="(m : Nat) : m * 1 = m"), "audit_pool"),
        (replace(fresh, expr=""), "hold_missing"),
        (replace(fresh, work=""), "hold_missing"),
        (replace(fresh, statement="-- mock"), "hold_parse"),
    ]
    counts = Counter()
    for r, expected in cases:
        observed = index.triage(r)
        if observed != expected:
            raise ValueError((observed, expected))
        counts[observed] += 1
    return dict(
        synthetic=True,
        protected_inputs=0,
        authorized_uses=[],
        decisions=counts,
        parameters=dict(shingle=4, jaccard=0.55, containment=0.80, minimum_contained=6),
    )


if __name__ == "__main__":
    print(json.dumps(rehearsal(), indent=2))
