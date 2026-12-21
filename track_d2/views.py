"""Dense and supervised records with parent identities, never from the compiler tree."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
import json
import re

from .corpus import sha
from .frontier import W, A, read_json, digest, check, inputs, MANIFEST
from .replay import validate, instrument
from .intake import RISK

KERNEL = "5b7da65b213e1a0c319749b45ee10b8e6618ac92982e257e801fddadff3e08a9"
SUB = "0cf8b2b243d3d244db68156ecd53117490338d1b87503a4a95e2a9abb55e3e93"


def compact(s):
    return digest(" ".join(s.split()))


def renderings(active, roots):
    import torch

    meta = read_json(A / "kernel-text/pool.json", KERNEL)
    sub = read_json(A / "subterms/pool.json", SUB)
    symbols = read_json(A / "alphabet.json", meta["alphabet"])["symbols"]
    table = [bytes([i]) for i in range(256)] + [None] * 3 + [x.encode() for x in symbols]
    path = roots / "kernel-text/pool.pt"
    if sha(path) != meta["data_sha"] or sub["parent"] != KERNEL:
        raise ValueError("historical lineage")
    arr = torch.load(path, weights_only=True, map_location="cpu").numpy()

    def decode(start, count):
        return b"".join(table[i] for i in arr[start : start + count].tolist()).decode()

    refs = read_json(A / "kernel-text/sources.json", meta["refs_sha"])
    parents = {}
    for r in refs:
        k = r["source"]
        if k not in active:
            continue
        parents[(r["group"], r["name"])] = k
        text = decode(r["offset"], r["tokens"] - 1)
        if digest(text) != r["rendered"]:
            raise ValueError("renderer mismatch")
        yield "kernel", k, text
    del arr
    path = roots / "subterms/pool.pt"
    if sha(path) != sub["sha256"]:
        raise ValueError("wrong subterm file")
    arr = torch.load(path, weights_only=True, map_location="cpu").numpy()
    for g, name, i, start, a, b in read_json(A / "subterms/sources.json", sub["sources_sha"]):
        k = parents.get((g, name))
        if k:
            if arr[start + a] != 257 or arr[start + a + 1 + b] != 258:
                raise ValueError("separator drift")
            yield "subgoal", k, decode(start, a) + "\n:= " + decode(start + a + 1, b)


def docs(group):
    pins = inputs(MANIFEST)
    for path in sorted((W / "modules").glob("*.json")):
        d = json.loads(path.read_text())
        if d["group"] == group:
            lines = validate(d, pins[int(path.stem)])
            yield path, d, lines


def dense(out):
    counts = Counter()
    excluded = set()
    for _, d, _ in docs("sft"):
        for r in d["decls"]:
            excluded.add(compact(r["head"].split(r["name"], 1)[-1]))
            excluded.update(compact(g) for g, a in r["actions"])
    active = set()
    seen = set()
    with out.open("x") as f:

        def emit(kind, parent, text):
            key = compact(text)
            if key in seen or RISK.search(text):
                counts[kind + "_excluded"] += 1
                return
            seen.add(key)
            print(json.dumps(dict(kind=kind, parent=parent, text=text), ensure_ascii=False), file=f)
            counts[kind] += 1

        for path, d, lines in docs("dense"):
            check()
            for r in d["decls"]:
                if compact(r["head"].split(r["name"], 1)[-1]) in excluded:
                    counts["cross_statement"] += 1
                    continue
                active.add(r["id"])
                emit("source", r["id"], r["head"] + r["body"])
                for g, a in r["actions"]:
                    if compact(g) in excluded:
                        counts["cross_goal"] += 1
                    else:
                        emit("state", r["id"], g + "\nby\n  " + a)
        (roots,) = (W / "bundles").glob("d01-*/artifacts")
        for kind, k, text in renderings(active, roots):
            if kind == "subgoal" and compact(text.rsplit("\n:= ", 1)[0]) in excluded:
                counts["cross_subgoal"] += 1
                continue
            emit(kind, k, text)
    print(json.dumps(dict(counts, sha=sha(out))))


def simple_header(head):
    # A complete declaration can elaborate even when the first := introduces a
    # field implementation, binder default, or local term rather than its proof.
    return (
        head.endswith(":=")
        and ":" in head[:-2]
        and not re.search(r'\b(let|have|where|do|match)\b|--|/-|"', head)
        and all(head.count(a) == head.count(b) for a, b in ("()", "[]", "{}", "⟨⟩", "⦃⦄", "⟦⟧"))
    )


def supervised(out):
    stats = Counter()
    seen = set()
    with out.open("x") as f:

        def emit(r, kind, prompt, answer):
            if not answer.strip() or compact(kind + " " + prompt + " " + answer) in seen:
                return
            seen.add(compact(kind + " " + prompt + " " + answer))
            print(json.dumps([r["id"], kind, prompt, answer], ensure_ascii=False), file=f)
            stats[kind] += 1

        for path, d, lines in docs("sft"):
            if not d["decls"]:
                continue
            rec = json.loads((W / "full-v3" / path.name).read_text())
            allowed = set(rec["passed"])
            if not allowed:
                continue
            if (
                rec["oid"] != d["oid"]
                or len(rec["checks"]) != 2
                or any(
                    c["status"] != "clean"
                    or c["source"] != digest(instrument(lines, d["decls"], bool(i)))
                    for i, c in enumerate(rec["checks"])
                )
            ):
                raise ValueError("invalid replay provenance")
            for r in d["decls"]:
                if r["id"] not in allowed:
                    continue
                if not simple_header(r["head"]):
                    stats["ambiguous"] += 1
                    continue
                # Whole source body, optional continuation from a real line break,
                # and screened state transitions belonging to this declaration.
                emit(r, "whole", r["head"], r["body"])
                body = r["body"].splitlines(True)
                if len(body) >= 4 and r["body"].strip().startswith("by"):
                    p = len(body) // 2
                    emit(r, "segment", r["head"] + "".join(body[:p]), "".join(body[p:]))
                for g, a in r["actions"]:
                    emit(r, "tactic", g, a)
    print(json.dumps(dict(stats, sha=sha(out))))


if __name__ == "__main__":
    import sys

    check()
    if sys.argv[1:] == ["dense"]:
        dense(W / "dense.jsonl")
    elif sys.argv[1:] == ["sft"]:
        supervised(W / "simple.jsonl")
    else:
        raise ValueError("dense or sft")
