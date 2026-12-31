"""Canonical producer-compatible features and private keyed storage."""

import hashlib
import json
import unicodedata
from pathlib import Path

CHILDREN = {
    "app": (1, 2),
    "forall": (2, 3),
    "lam": (2, 3),
    "let": (1, 2, 3),
    "proj": (3,),
    "sort": (),
    "b": (),
    "const": (),
    "n": (),
    "str": (),
}


def encode(v):
    return json.dumps(
        v, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def h(v):
    return hashlib.sha256(encode(v)).hexdigest()


def seal(key, raw):
    return hashlib.blake2b(bytes.fromhex(raw), key=key, digest_size=24).hexdigest()


def features(tokens, ty):
    result = {}
    if tokens:
        t = [unicodedata.normalize("NFC", s) for s in tokens]
        result["surface"] = [h(t), sorted({h(t[i : i + 5]) for i in range(max(1, len(t) - 4))})]
    if ty:
        seen = set()

        def visit(node):
            size = 1 + sum(visit(node[i]) for i in CHILDREN[node[0]])
            if 3 <= size <= 32:
                seen.add(h(node))
            return size

        visit(ty[1])
        result["type"] = [h(ty), sorted(seen)]
    return result


def sealed(key, feat):
    return {k: [seal(key, a), sorted(seal(key, x) for x in b)] for k, (a, b) in feat.items()}


def file_hash(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def finish(data, files):
    data["files"] = {s: file_hash(s) for s in files}
    with open("receipt.json", "xb") as f:
        f.write(encode(data) + b"\n")


def graph_features(graph):
    """Hash canonical expanded trees with bounded intermediate byte strings."""
    arity, root, nodes = graph
    sizes = []
    pieces = []
    seen = set()
    for i, node in enumerate(nodes):
        positions = CHILDREN[node[0]]
        if any(type(node[k]) != int or not 0 <= node[k] < i for k in positions):
            raise ValueError("graph")
        size = 1 + sum(sizes[node[k]] for k in positions)
        # Store small JSON byte strings once. Larger concatenations retain
        # references so a repeated large term never expands in memory.
        if not positions:
            value = encode(node)
        else:
            segments = [b"[" + encode(node[: positions[0]])[1:-1]]
            for k in positions:
                segments.extend([b",", pieces[node[k]]])
            if positions[-1] + 1 < len(node):
                segments.extend([b",", encode(node[positions[-1] + 1 :])[1:-1]])
            segments.append(b"]")
            if all(isinstance(x, bytes) for x in segments) and sum(map(len, segments)) <= 16384:
                value = b"".join(segments)
            else:
                value = tuple(segments)
        sizes.append(size)
        pieces.append(value)
        if 3 <= size <= 32:
            seen.add(stream_hash(value))
    return [stream_hash((b"[" + encode(arity) + b",", pieces[root], b"]")), sorted(seen)]


def stream_hash(data):
    ctx = hashlib.sha256()
    stack = [data]
    while stack:
        piece = stack.pop()
        if isinstance(piece, bytes):
            ctx.update(piece)
        else:
            stack.extend(reversed(piece))
    return ctx.hexdigest()
