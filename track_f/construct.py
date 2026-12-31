"""Deterministic proof diagrams. Only abstract generator specifications enter here."""

from hashlib import sha256
from itertools import product


def split(key):
    return (
        "reserve"
        if sha256(("track-f/v1/" + key).encode()).digest()[0] < 51
        else "train"
    )


def forest(n):
    """All planar matchings, '(' left adjoint, ')' right adjoint."""
    if not n:
        yield ""
    for k in range(n):
        for a, b in product(forest(k), forest(n - 1 - k)):
            yield "(" + a + ")" + b


def diagrams(max_pairs):
    # Irreducible boundary, single central object. Duality swaps the two forests.
    for size in range(2, max_pairs + 1):
        for n in range(size + 1):
            for a, b in product(forest(n), forest(size - n)):
                if a <= b:
                    yield "adj/" + a + "/" + b


def boundary(tree, upper, counter):
    out, stack = [], []
    for ch in tree:
        if ch == "(":
            i = next(counter)
            stack.append(i)
        else:
            i = stack.pop()
        out.append(("g" if (ch == "(") == upper else "f", i))
    return tuple(out)


def contract(word, upper):
    """Remove leaves inside-out. Reverse these edges to prove the upper leg."""
    pair = ("g", "f") if upper else ("f", "g")
    while word:
        k = next(
            j
            for j, (p, q) in enumerate(zip(word, word[1:]))
            if (p[0], q[0]) == pair and p[1] == q[1]
        )
        short = word[:k] + word[k + 2 :]
        yield (short, word, k) if upper else (word, short, k)
        word = short


def apply(word):
    term = "x"
    for f, i in reversed(word):
        term = f"({f} {i} {term})"
    return term


def adjoint(key):
    _, a, b = key.split("/")
    count = (len(a) + len(b)) // 2
    names = [f"i{n}" for n in range(count)]
    counter = iter(names)
    lo, hi = boundary(a, False, counter), boundary(b, True, counter)
    edges = [*contract(lo, False), *reversed(list(contract(hi, True)))]
    assert len(edges) == count and edges[0][0] == lo and edges[-1][1] == hi
    binder = (
        "(α ι : Type) (r : α → α → Prop) (f g : ι → α → α)\n"
        "    (refl : ∀ x, r x x) (trans : ∀ {a b c}, r a b → r b c → r a c)\n"
        "    (adj : ∀ i a b, r (f i a) b ↔ r a (g i b))\n"
    )
    used = {f for src, _, k in edges for f, _ in src[:k]}
    for op in sorted(used):
        binder += f"    (mono_{op} : ∀ i {{a b}}, r a b → r ({op} i a) ({op} i b))\n"
    head = (
        binder + f"    ({' '.join(names)} : ι) (x : α) : r {apply(lo)} {apply(hi)} :="
    )
    lines = [" by"]
    proof = "h0"
    for j, (src, dst, k) in enumerate(edges):
        assert not j or src == edges[j - 1][1]
        long = max((src, dst), key=len)
        i, arg = long[k][1], apply(long[k + 1 :])
        direction = "mp" if len(src) < len(dst) else "mpr"
        term = f"((adj {i} _ _).{direction} (refl {arg}))"
        for op, index in reversed(src[:k]):
            term = f"(mono_{op} {index} {term})"
        lines.append(f"  have h{j} : r {apply(src)} {apply(dst)} := {term}")
        if j:
            proof = f"(trans {proof} h{j})"
    return head, "\n".join(lines + [f"  exact {proof}"])


# Each transformer pulls a fold back along a different list operation.
# Composition starts at the input end and changes the internal accumulator step.
def folds(depth):
    for n in range(1, depth + 1):
        for ops in product("mfb", repeat=n):
            if not any(i == j or (i, j) == ("m", "f") for i, j in zip(ops, ops[1:])):
                yield "fold/" + "".join(ops)


def fold(key):
    ops = key.split("/")[1]
    args = ["(α σ : Type) (step : σ → α → σ)"]
    stream = "xs"
    for j, op in enumerate(ops):
        kind, fn = dict(m=("α", "map"), f=("Bool", "filter"), b=("List α", "flatMap"))[
            op
        ]
        args.append(f"(t{j} : α → {kind})")
        stream = f"({stream}.{fn} t{j})"
    step = "step"
    for j in reversed(range(len(ops))):
        a, x = f"s{j}", f"x{j}"
        expr = dict(
            m=f"{step} {a} (t{j} {x})",
            f=f"if t{j} {x} then {step} {a} {x} else {a}",
            b=f"(t{j} {x}).foldl {step} {a}",
        )[ops[j]]
        step = f"(fun {a} {x} => {expr})"
    head = (
        " ".join(args)
        + f" (xs : List α) (z : σ) :\n    {stream}.foldl step z = xs.foldl {step} z :="
    )
    proof = [" by"]
    for j, op in enumerate(ops):
        fn, body, rules = {
            "m": ("map", f"s a (t{j} x)", "List.map_cons"),
            "f": ("filter", f"if t{j} x then s a x else a", "List.filter_cons"),
            "b": ("flatMap", f"(t{j} x).foldl s a", "List.flatMap_cons, List.foldl_append"),
        }[op]
        proof.extend([
            f"  have fuse{j} (ys : List α) (s : σ → α → σ) (z : σ) :",
            f"      (ys.{fn} t{j}).foldl s z = ys.foldl (fun a x => {body}) z := by",
            "    induction ys generalizing z with",
            "    | nil => simp",
            "    | cons x ys ih =>",
            f"      simp only [{rules}, List.foldl_cons, ih]",
        ])
        if op == "f":
            proof.append("      split <;> simp_all")
    rewrites = ", ".join(f"fuse{j}" for j in reversed(range(len(ops))))
    proof.append(f"  rw [{rewrites}]")
    return head, "\n".join(proof)


def render(key):
    if split(key) != "train":
        raise ValueError("family reserved")
    if key.startswith("adj/"):
        return adjoint(key)
    if key.startswith("fold/"):
        return fold(key)
    raise ValueError("unknown domain")
