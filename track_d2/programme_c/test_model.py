"""Offline comparisons. Upstream source is parsed as data only."""
import ast
import random
import subprocess
import unittest
from pathlib import Path
from .model import Policy, SCIENCE, SHAPES, count, depth, encode, order, structure, tg, torch


def syntax(source):
    return {x.name: ast.dump(x) for x in ast.walk(ast.parse(source))
            if isinstance(x, (ast.FunctionDef, ast.ClassDef))}


class Interface(unittest.TestCase):
    def test_pin(self):
        ref = syntax(subprocess.check_output(["git", "show", SCIENCE + ":scripts/train_tacgen.py"]))
        local = syntax(Path(tg.__file__).read_bytes())
        for name in ("Block", "rope", "_init", "build_vocab", "encode", "batchify", "greedy_batch"):
            self.assertEqual(local[name], ref[name], name)

    def test_six(self):
        expected = [42292608, 42189952, 21288064, 42188160, 42188160, 83982976]
        with torch.device("meta"):
            for arm, n in zip(SHAPES, expected, strict=True):
                m = Policy(arm, {i:i+4 for i in range(433)})
                self.assertEqual(n, count(arm, 437))
                self.assertIs(m.emb.weight, m.head.weight)

    def test_encoding(self):
        g = "x : Nat\n" * 180 + "⊢ x = x"
        v = tg.build_vocab([(g, "rfl")] * 20)
        row = encode(g, " rfl ", v)
        self.assertEqual(row[1], 1201)
        self.assertEqual(row[0][-1], tg.EOS)
        ids, labels = tg.batchify([row, encode("⊢ x = x", "rfl", v)], "cpu")
        self.assertEqual((labels != -100).sum(), 8)
        self.assertEqual(labels[0,1200], v["r"])
        with self.assertRaises(ValueError):
            encode(g, " " * 192 + "x", v)

    def test_structure(self):
        v = {c:i+4 for i,c in enumerate("xy()⟨⟩\n")}
        for s in ["x(⟨" + "x"*25 + "⟩)\ny(x)", "(" * 28 + ")"*27, "))x(\n"+"x"*34]:
            ids = torch.tensor([encode(s, "x", v)[0]])
            edges = structure(ids, v)[0]
            last, rows, level = {}, [], 0
            for j, c in enumerate(s):
                level += int(c in "(⟨") - int(c in ")⟩")
                d = max(level,0)
                if c in "(⟨" and 1 <= d <= 24:
                    last[d] = j
                q = d + int(c in ")⟩")
                rows.append(((q, last.get(q,-1)), {p for k,p in last.items() if k <= q}))
            for i,(group,parents) in enumerate(rows):
                for j,(other,_) in enumerate(rows):
                    want = group == other or j in parents or abs(i-j)<=16 or j==0 or s[j-1]=="\n"
                    self.assertEqual(bool(edges[i,j]), want)
            self.assertTrue(edges[len(s):].all())

    def test_order(self):
        rng = random.Random(1101)
        self.assertEqual(max(depth(rng) for _ in range(200)), 6)
        orders = [order(193, 101, e) for e in range(4)]
        self.assertEqual(len(set(map(tuple, orders))), 4)
        for row in orders:
            self.assertEqual(sorted(row), list(range(193)))
