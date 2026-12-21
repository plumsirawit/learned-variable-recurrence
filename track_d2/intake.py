"""Private non-executable text inventory. No code from a downloaded tarball is run."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import tarfile
import tomllib

from .frontier import W, ROOT, check, digest
from .corpus import sha, HERE, EMAIL
from .screen import signature, near

# Library subtrees only. Mixed-license directories, tests, examples and data excluded.
CODE = {
    "sympy": "sympy/",
    "scipy": "scipy/",
    "numpy": "numpy/",
    "scikit-learn": "sklearn/",
    "statsmodels": "statsmodels/",
    "julia": "base/",
}
SKIP = re.compile(
    r"(?i)(?:^|/)(?:tests?|dev|benchmarks?|datasets?|data|externals?|compat|third_party|vendor|_lib|examples?|_?vendored|parsing|licenses?|doc|old|generated|test_\w+)(?:/|\.)|(?:crypto|security|password|hack|rsa_|attack|sat_solver|mini.?f2f|putnam|olympiad)"
)
RISK = re.compile(
    r"(?i)\b(?:gpl|lgpl|agpl|mpl|gnu general public|creative commons|no redistribution|noncommercial|all rights reserved by|proprietary|olympiad|putnam|mini.?f2f|usamo|aime|proofnet|sorryAx|admit|sorry|oops|cheat_tac|new_axiom|mk_thm|skip_proof|native_decide|run_tac|axiomatization|cryptanalysis|ransomware)\b|\x00|\ufffd"
)
NOTICES = re.compile("(?i)(?:^|/)(?:copyrights?|copying|licen[cs]es?|notice)(?:$|[._-])")


EXTRA = {
    "Reference-LAPACK_lapack": (("SRC/", "BLAS/SRC/"), (".f", ".f90")),
    "stan-dev_math": ("stan/math/", ".hpp"),
    "jax-ml_jax": ("jax/_src/", ".py"),
    "boostorg_math": ("include/boost/math/", ".hpp"),
    "tensorflow_probability": ("tensorflow_probability/python/", ".py"),
    "mpmath_mpmath": ("mpmath/", ".py"),
}


def select(name, path, meta):
    if SKIP.search(path):
        return None
    if name in EXTRA:
        prefix, suffix = EXTRA[name]
        if path.startswith(prefix) and path.lower().endswith(suffix) and not path.endswith("_test.py"):
            return "code"
        return None
    if name == "mirror-afp-devel" and path.startswith("thys/") and path.endswith(".thy"):
        entry = path.split("/")[1]
        return "afp" if meta.get(entry) == "bsd" else None
    if name == "mirror-isabelle" and path.startswith("src/HOL/") and path.endswith(".thy"):
        return "isabelle"
    if (
        name == "hol-light"
        and path.startswith(("Multivariate/", "Library/", "Complex/", "realanalysis/"))
        and path.endswith(".ml")
    ):
        return "hol"
    if (
        name in CODE
        and path.startswith(CODE[name])
        and path.endswith(".jl" if name == "julia" else ".py")
    ):
        return "code"


def archive(name, path, out):
    meta = {}
    forbidden = set()
    notices = []
    with tarfile.open(path, "r|gz") as tf:
        for f in tf:
            rel = f.name.partition("/")[2]
            if not f.isfile():
                continue
            if NOTICES.search(rel):
                notices.append(rel)
                if "/" in rel and rel not in {"thys/LICENSE", "thys/LICENSE.LGPL"}:
                    forbidden.add(rel.rsplit("/", 1)[0] + "/")
            if rel.startswith("metadata/entries/") and rel.endswith(".toml"):
                meta[Path(rel).stem] = tomllib.loads(tf.extractfile(f).read().decode()).get("license")
    if not notices and not meta:
        raise ValueError("missing notice")
    print(json.dumps(dict(name=name, notices=len(notices), entries=Counter(meta.values()))), flush=True)
    (out / (name + ".rights")).write_text(json.dumps(dict(notices=notices, entries=meta)))
    with tarfile.open(path, "r|gz") as tf:
        for f in tf:
            rel = f.name.partition("/")[2]
            stream = select(name, rel, meta)
            if not stream or not f.isfile() or not 512 <= f.size <= 1200000:
                continue
            if any(rel.startswith(d) for d in forbidden):
                continue
            try:
                text = tf.extractfile(f).read().decode()
            except UnicodeError:
                continue
            yield stream, name, rel, text


def candidates(out, more):
    check()
    for line in (HERE / ("mathcode.lock" if more else "upstream.lock")).read_text().splitlines():
        repo, rev, h, filename = line.split()
        if sha(W / "upstream" / filename) != h:
            raise ValueError("tar digest")
        yield from archive(
            filename.removesuffix(".tar.gz") if more else repo.split("/")[1],
            W / "upstream" / filename,
            out,
        )
    if more:
        return
    lean = ROOT / "lean-4.37.0-rc2-linux/src/lean"
    for sub in ["Init", "Std", "Lean"]:
        for file in sorted((lean / sub).rglob("*.lean")):
            if not SKIP.search(str(file.relative_to(lean))) and file.is_file() and not file.is_symlink():
                text = file.read_text()
                if "Apache" in text[:1024]:
                    yield "leanlib", "lean4", str(file.relative_to(lean)), text


def main(out, more=False):
    out.mkdir(mode=0o700)
    seen = set()
    index = defaultdict(list)
    counts = defaultdict(Counter)
    with (out / "files.jsonl").open("x") as f:
        for i, (kind, name, rel, text) in enumerate(candidates(out, more)):
            if i % 200 == 0:
                check()
            stats = counts[name]
            stats["considered"] += 1
            if RISK.search(text) or max(map(len, text.splitlines()), default=0) > 8000:
                stats["markers"] += 1
                continue
            cleaned = EMAIL.sub("[email]", text) if "@" in text else text
            norm = " ".join(cleaned.lower().split())
            if len(norm) < 512 or digest(norm) in seen:
                stats["short_or_exact"] += 1
                continue
            hashes = signature(norm.encode())
            keys = list(combinations(hashes[:8], 2))
            sample = set(hashes)
            if len(sample) < 256 or any(near(sample, other) for k in keys for other in index[k]):
                stats["near_or_low_diversity"] += 1
                continue
            seen.add(digest(norm))
            for k in keys:
                index[k].append(sample)
            print(
                json.dumps(
                    dict(kind=kind, origin=name, path=rel, id=digest(text), text=cleaned),
                    ensure_ascii=False,
                ),
                file=f,
            )
            stats["kept"] += 1
            stats["bytes"] += len(cleaned.encode())
    print(json.dumps(dict(files=counts, sha=sha(out / "files.jsonl"))))


if __name__ == "__main__":
    extra = sys.argv[1:] == ["more"]
    main(W / ("more" if extra else "screened"), extra)
