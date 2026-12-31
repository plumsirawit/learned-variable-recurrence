"""Compact serialization of chains of implications. No Mathlib inputs."""
import random
import re
import subprocess
import tempfile
import time

from .control import ROOT
from .verify import LEAN


def generate(seed=20261211, n=12288):
    rng = random.Random(seed)
    rows = {}
    while len(rows) < n+96:
        d = 1 + len(rows)%3
        nodes = rng.sample('ABCDEFG', 7)
        edges = list(zip(nodes, nodes[1:]))
        rng.shuffle(edges)
        src = ''.join(a+b for a,b in edges) + nodes[0] + nodes[d]
        path = ''.join(str(edges.index(pair)) for pair in zip(nodes, nodes[1:d+1]))[::-1]
        rows[src] = path
    pairs = list(rows.items())
    return pairs[96:], pairs[:96]


def solve(src):
    incoming = {src[i+1]: (src[i], str(i//2)) for i in range(0,12,2)}
    x, path = src[-1], ''
    while x != src[-2]:
        x, label = incoming[x]
        path += label
    return path


def theorem(src, path, i):
    if not re.fullmatch('[0-5]{1,3}', path):
        raise ValueError(path)
    args = ' '.join(f'(f{j//2} : {src[j]} → {src[j+1]})' for j in range(0,12,2))
    proof = 'h'
    for a in reversed(path):
        proof = f'(f{a} {proof})'
    return f'theorem d{i} (A B C D E F G : Prop) {args} (h : {src[-2]}) : {src[-1]} := {proof}\n#print axioms d{i}\n'


def replay(dev, pred):
    # Compile each exact path in one dependency-free batch. Fail the whole run on any error.
    code = ''.join(theorem(src, p, i) for i, ((src, _), p) in enumerate(zip(dev, pred, strict=True))
                   if solve(src) == p)
    if not code:
        return 0, 0.
    begin = time.monotonic()
    with tempfile.NamedTemporaryFile('w', dir=ROOT, suffix='.lean') as f:
        f.write("set_option linter.unusedVariables false\n" + code)
        f.flush()
        r = subprocess.run([LEAN, '-j1', f.name], text=True, capture_output=True, timeout=30)
    lines = r.stdout.splitlines()
    if r.returncode or len(lines) != code.count('#print') or not all(
            line.endswith('does not depend on any axioms') for line in lines):
        raise RuntimeError(r.stdout[:600]+r.stderr[:200])
    return len(lines), time.monotonic()-begin
