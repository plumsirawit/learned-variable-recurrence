"""Construct the fixed F2 student projection and separate provenance ledgers."""

from collections import Counter, defaultdict
import json
import re
import unicodedata

from .f2_scan import F, REPORT, read, clean
from .f2_replay import prepared
from .frontier import MANIFEST, inputs, digest, check, NAME, W
from .replay import instrument
from .corpus import sha
from .views import renderings

DENSE = ("source", "definition", "state", "term", "subterm")
SFT = ("whole", "segment", "action")
CHANNELS = DENSE + SFT
DIAGNOSTIC = re.compile(
    r"(?i)unsolved goals|unknown (?:constant|identifier)|type mismatch|unexpected token|declaration uses|tactic .*failed|no goals to be solved|deprecation|please |the following|declaration has|simp made no progress|^info:|\b(?:assistant|system|user|instruction|explanation|reasoning|solution|diagnostic):|<\||\|>|\[sorry|\(sorry|\b(?:sorry|admit)\b|\bby\?\b|_proof_\d+|<think>|[\x00-\x08\x0b-\x1f\x7f]"
)


def evidence(name):
    return json.loads((REPORT / (name + ".json")).read_text())


def compact(s):
    return digest(" ".join(unicodedata.normalize("NFKC", s).casefold().split()))


def key(r):
    return compact(r["head"][NAME.match(r["head"]).end(1) :])


def formal(s):
    return (
        isinstance(s, str)
        and 0 < len(s) <= 64000
        and bool(s.strip())
        and not DIAGNOSTIC.search(s)
        and not any(x in s for x in ("/-", "-/", "--", '"', "\u200b", "\ufeff"))
        and not re.search("[\u202a-\u202e\u2066-\u2069]", s)
        and clean(s) == s
    )


def goal(s):
    if not formal(s) or "⊢" not in s or s.rstrip().endswith("⊢"):
        return False
    return all(
        not line
        or line.startswith((" ", "\t", "⊢ "))
        or ":" in line
        or re.fullmatch(r"case [\w'.✝₀-₉]+", line)
        for line in s.splitlines()
    )


def actions(r):
    for g, a in r["actions"]:
        action = clean(a)
        if (
            action
            and formal(action)
            and goal(g)
            and " ".join(action.split()) in " ".join(r["body"].split())
        ):
            yield g, action


def documents(pins):
    paths = sorted((F / "input").glob("*.json"))
    if len(paths) != 3547:
        raise ValueError("coverage")
    for path in paths:
        check()
        doc = read(path, pins)
        rec = json.loads((F / "parsed" / path.name).read_text())
        if rec["status"] != "ok":
            continue
        alt, rows = prepared(doc, rec)
        if doc["group"] == "sft":
            cert = json.loads((F / "cert" / path.name).read_text())
            if not cert["passed"]:
                continue
            if (
                cert["oid"] != doc["oid"]
                or len(cert["checks"]) != 2
                or any(
                    c["status"] != "clean"
                    or c["source"] != digest(instrument(alt.splitlines(True), rows, bool(i)))
                    for i, c in enumerate(cert["checks"])
                )
            ):
                raise ValueError("certification mismatch")
            good = set(cert["passed"])
            rows = [r for r in rows if r["id"] in good]
        yield doc, alt, rec, rows


def strategy(body):
    t = body.strip()
    if re.match(r"by\b", t):
        # A coarse tactic-family proxy only. Do not claim strategy independence.
        m = re.search(r"[\w.]+", t[2:])
        return "tac-" + m[0] if m else "tac-other"
    return "term"


def build():
    check()
    pins = inputs(MANIFEST)
    docs = list(documents(pins))
    exclude = set()
    forbidden = set()
    for d, alt, rec, rows in docs:
        if d["group"] == "sft":
            exclude.update(key(r) for r in rows)
            forbidden.update(compact(g) for r in rows for g, a in actions(r))
    parents = {}
    active = set()
    counts = Counter()
    stats = defaultdict(Counter)
    topics = defaultdict(Counter)
    ids = defaultdict(set)
    strategies = defaultdict(set)
    seen = set()
    dest = F / "formal"
    dest.mkdir(mode=0o700)
    with (dest / "examples.jsonl").open("x") as out, (dest / "parents.jsonl").open("x") as audit:

        def emit(kind, uid, x, y=""):
            if not formal(x) or (y and not formal(y)) or (kind in SFT and not y):
                counts[kind + "_rejected"] += 1
                return False
            h = (kind, compact(x), compact(y))
            if h in seen:
                counts[kind + "_duplicate"] += 1
                return False
            seen.add(h)
            print(json.dumps([kind, uid, x, y], ensure_ascii=False), file=out)
            counts[kind] += 1
            return True

        for d, alt, rec, rows in sorted(docs, key=lambda z: z[0]["group"], reverse=True):
            group = d["group"]
            path = d["path"]
            topic = path.split("/")[1]

            def parent(uid, family):
                parents[uid] = (group, path, family)
                print(json.dumps([uid, group, path, d["oid"], family]), file=audit)

            if group == "dense":
                text = alt.encode()
                for a, b in rec["defs"]:
                    s = text[a:b].decode()
                    uid = digest(s)
                    if emit("definition", uid, s):
                        parent(uid, compact(s))
            for r in rows:
                uid = r["id"]
                h, b = r["head"], r["body"]
                family = key(r)
                if group == "dense" and family in exclude:
                    counts["cross_statement"] += 1
                    continue
                if family in ids[group]:
                    counts[group + "_variant"] += 1
                    continue
                kept = emit("whole", uid, h, b) if group == "sft" else emit("source", uid, h + b)
                if not kept:
                    continue
                ids[group].add(family)
                parent(uid, family)
                strat = strategy(b)
                strategies[group].add(strat)
                topics[group][topic] += 1
                stats[group]["tactic" if strat != "term" else "term"] += 1
                if group == "dense":
                    active.add(uid)
                else:
                    lines = b.splitlines(True)
                    if len(lines) >= 4 and strat != "term":
                        mid = len(lines) // 2
                        emit("segment", uid, h + "".join(lines[:mid]), "".join(lines[mid:]))
                for g, a in actions(r):
                    if group == "sft":
                        emit("action", uid, g, a)
                    elif compact(g) in forbidden:
                        counts["cross_state"] += 1
                    else:
                        emit("state", uid, g, a)
        (roots,) = (W / "bundles").glob("d01-*/artifacts")
        for kind, uid, text in renderings(active, roots):
            if uid not in parents or parents[uid][0] != "dense":
                raise ValueError("unapproved term parent")
            if kind == "subgoal" and compact(text.rsplit("\n:= ", 1)[0]) in forbidden:
                counts["cross_subterm"] += 1
                continue
            emit("term" if kind == "kernel" else "subterm", uid, text)
    if ids["sft"] & ids["dense"]:
        raise ValueError("statement crossing")
    coverage = {}
    for group in ["dense", "sft"]:
        paths = {p for g, p, h in parents.values() if g == group}
        coverage[group] = dict(
            statements=len(ids[group]),
            files=len(paths),
            topics=topics[group],
            folders=len({p.rsplit("/", 1)[0] for p in paths}),
            styles=stats[group],
            first_tactic_keys=len(strategies[group] - {"term"}),
        )
    print(
        json.dumps(
            dict(
                counts=counts,
                coverage=coverage,
                sha=sha(dest / "examples.jsonl"),
                parents=sha(dest / "parents.jsonl"),
            )
        )
    )


if __name__ == "__main__":
    build()
