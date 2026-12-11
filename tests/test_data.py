import itertools
import random

import numpy as np
import pytest

from lvr import data as D


def perm_compose_reference(sigma, word):
    """Independent reference: express each generator as a permutation of positions
    (new[pi[j]] = old[j]) and compose."""
    n = len(sigma)
    alpha = [(j + 1) % n for j in range(n)]            # position j -> j+1
    beta = list(range(n)); beta[0], beta[1] = 1, 0
    arr = list(sigma)
    for c in word:
        pi = alpha if c == "a" else beta
        new = [None] * n
        for j in range(n):
            new[pi[j]] = arr[j]
        arr = new
    return arr


def test_t2_hand_examples():
    s = [0, 1, 2, 3, 4, 5, 6, 7]
    assert D.apply_word(s, "a") == [7, 0, 1, 2, 3, 4, 5, 6]
    assert D.apply_word(s, "b") == [1, 0, 2, 3, 4, 5, 6, 7]
    assert D.apply_word(s, "ab") == [0, 7, 1, 2, 3, 4, 5, 6]
    assert D.apply_word(s, "a" * 8) == s
    assert D.apply_word(s, "bb") == s


def test_t2_matches_reference():
    r = random.Random(1)
    for _ in range(500):
        s = list(range(8)); r.shuffle(s)
        w = "".join(r.choice("ab") for _ in range(r.randint(1, 16)))
        assert D.apply_word(s, w) == perm_compose_reference(s, w)


def test_t1_brute_and_layout():
    r = random.Random(2)
    for h in range(1, 17):
        e = D.gen_t1(r, h)
        succ = [e.tokens[2 + 2 * v] - D.NUM0 for v in range(32)]
        assert [e.tokens[1 + 2 * v] - D.NUM0 for v in range(32)] == list(range(32))
        start = e.tokens[66] - D.NUM0
        assert e.tokens[65] == D.START and e.tokens[67] == D.HOPS and e.tokens[68] - D.NUM0 == h
        v = start
        for _ in range(h):
            v = succ[v]
        assert e.label[0] == v and sorted(succ) == list(range(32))


def test_t3_eval_and_depth():
    assert D.eval_tree(("+", 16, 5)) == 4
    assert D.eval_tree(("-", 3, 5)) == 15
    assert D.eval_tree(("*", ("+", 2, 3), 4)) == 3
    r = random.Random(3)
    for d in range(1, 6):
        for _ in range(200):
            e = D.gen_t3(r, d)
            assert e.difficulty == d and e.meta["n_nodes"] <= 63


def _parse_prefix(toks):
    it = iter(toks)
    inv = {v: k for k, v in D.OP_TOK.items()}

    def rec():
        t = next(it)
        if t in inv:
            return (inv[t], rec(), rec())
        return t - D.NUM0
    return rec()


def test_t3_label_from_tokens():
    r = random.Random(4)
    for _ in range(300):
        e = D.gen_t3(r, r.randint(2, 5))
        body = [t for t in e.tokens[1:D.QUERY_START] if t != D.PAD]
        assert D.eval_tree(_parse_prefix(body)) == e.label[0]


def test_t4_chain_and_acyclic():
    r = random.Random(5)
    for h in range(1, 17):
        for _ in range(50):
            e = D.gen_t4(r, h)
            succ = [None if e.tokens[2 + 2 * v] == D.TERM else e.tokens[2 + 2 * v] - D.NUM0 for v in range(32)]
            start = e.tokens[66] - D.NUM0
            v, steps, seen = start, 0, set()
            while succ[v] is not None:
                assert v not in seen
                seen.add(v); v = succ[v]; steps += 1
            assert steps == h and v == e.label[0]


def test_relabel_invariance_t1():
    """Relabeling vertices consistently maps the answer through the same relabeling."""
    r = random.Random(6)
    succ = list(range(32)); r.shuffle(succ)
    pi = list(range(32)); r.shuffle(pi)
    succ2 = [0] * 32
    for v in range(32):
        succ2[pi[v]] = pi[succ[v]]
    for h in range(1, 9):
        assert pi[D.solve_t1(succ, 5, h)] == D.solve_t1(succ2, pi[5], h)


def test_layout_and_padding():
    r = random.Random(7)
    for t in D.TASKS:
        for d in itertools.chain(*D.DIFFICULTY[t]):
            e = D.GEN[t](r, d)
            assert len(e.tokens) == D.SEQ_LEN and e.tokens[0] == D.TASK_TOK[t]
            assert e.tokens[D.QUERY_START:] == [D.QUERY] * 8
            assert max(e.tokens) < D.VOCAB_SIZE
            n_out = 8 if t == 2 else 1
            assert all(0 <= v < D.NUM_CLASSES for v in e.label[:n_out])
            assert all(v == D.IGNORE for v in e.label[n_out:])
            # no label tokens leak into query slots / no answer channel
            assert D.QUERY not in e.tokens[:D.QUERY_START]


def test_split_determinism_and_disjoint():
    a = D.generate_split(2, "x", 300, range(1, 9), 99, set())
    b = D.generate_split(2, "x", 300, range(1, 9), 99, set())
    assert np.array_equal(a["tokens"], b["tokens"])
    c = D.generate_split(2, "y", 300, range(1, 9), 99, a["hashes"])
    assert not (c["hashes"] & a["hashes"])
    assert list(a["difficulty"][:8]) == list(range(1, 9))
