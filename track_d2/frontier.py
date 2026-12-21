"""Rejoin historical declaration hashes with only permitted Git sources and trace IDs."""

from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
import re

from .allowlist import inputs, sources
from .corpus import pairs, sha
from .guard import ROOT, check

W = ROOT / "ready"
A = ROOT / "d01-15d592d.Er56d1uL/artifacts"
MANIFEST = A / "data-v2/trace_manifest.json"
RICH = "31ae4e4c1279198e74bf440dbdce1fb482e9b6bc9c1349ad9ad68807d89ab596"
NAME = re.compile(r"^(?:theorem|lemma) +([\w'₀-₉]+(?:\.[\w'₀-₉]+)*)(?=[\s:({\[])")
BAD = re.compile(
    r"\b(sorry|sorryAx|admit|axiom|unsafe|native_decide|run_tac|implemented_by)\b|mini.?f2f|putnambench|#eval",
    re.I,
)


def digest(text):
    return sha256(text.encode()).hexdigest()


def split(path):
    bucket = int(digest("D2-v1/" + path.rsplit("/", 1)[0]), 16) % 100
    return "hold" if bucket < 5 else "sft" if bucket < 35 else "dense"


def read_json(file, expected):
    if sha(file) != expected:
        raise ValueError("file drift")
    return json.loads(file.read_bytes())


def recover(lines, r):
    remaining = r["tokens"] - 1
    parts = []
    for line in lines[r["line"] - 1 :]:
        parts.append(line)
        text = "".join(parts).strip()
        if len(text) > remaining:
            break
        if digest(text) == r["text"]:
            return text


def inventory(out):
    check()
    refs = defaultdict(list)
    for r in read_json(A / "rich/sources.json", RICH):
        refs[r["file"]].append(r)
    approved = {p: h for p, _, h in inputs(MANIFEST)}
    eligible = set(map(tuple, pairs(A / "data-v2/pairs.json")))
    if set(refs) - set(approved):
        raise ValueError("unknown source")
    counts = defaultdict(Counter)
    out.mkdir(mode=0o700)
    for j, (path, oid, raw) in enumerate(sources(MANIFEST, ROOT / "eligible.git")):
        check()
        group = split(path)
        count = counts[group]
        count["files"] += 1
        if group == "hold":
            continue
        trace = ROOT / "traces" / (path.replace("/", "__") + ".json.gz")
        if sha(trace) != approved[path]:
            raise ValueError("trace drift")
        data = json.loads(gzip.decompress(trace.read_bytes()))
        if data["file"] != path or data["errors"]:
            raise ValueError("trace identity")
        lines = raw.splitlines(keepends=True)
        decls = []
        actions = defaultdict(list)
        for t in data["tactics"]:
            g, a = t["goals"], t["tactic"].strip()
            if (g, a) in eligible and not BAD.search(g + a):
                actions[(t["decl_line"], t["decl"])].append((g, a))
        for r in refs[path]:
            text = recover(lines, r)
            if text is None:
                count["no_span"] += 1
                continue
            m = NAME.match(text)
            if not m or BAD.search(text):
                count["excluded"] += 1
                continue
            line = r["line"]
            name = m[1]
            head, sep, body = text.partition(":=")
            if (
                not sep
                or not body.strip()
                or ":=" in head
                or not "".join(lines[line - 1 : line - 1 + len(text.splitlines())]).rstrip() == text
                or re.search(r"(?m)^\S", "\n".join(text.splitlines()[1:]))
            ):
                count["ambiguous"] += 1
                continue
            ex = dict(
                line=line,
                name=name,
                head=head + sep,
                body=body,
                id=r["text"],
                actions=actions[(line, name)],
            )
            decls.append(ex)
            count["actions"] += len(ex["actions"])
            count["proofs"] += 1
        doc = dict(path=path, oid=oid, group=group, raw=raw, decls=decls)
        (out / f"{j:04}.json").write_text(json.dumps(doc, ensure_ascii=False))
    print(json.dumps(counts))


if __name__ == "__main__":
    inventory(W / "modules")
