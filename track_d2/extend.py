"""Additional review pool, with source-specific supervised and LM fields."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
from itertools import combinations
import json
import re
import tarfile

from .acquire import X
from .bpe import E, tokenizer
from .candidates import BLOCK, norm
from .corpus import EMAIL, LICENSES, HERE, batches, sha
from .frontier import check, digest
from .intake import RISK, SKIP
from .screen import signature, near

OUT = X / "review"
CUES = (
    "theorem",
    "lemma",
    "proof",
    "equation",
    "algebra",
    "calculus",
    "integral",
    "derivative",
    "matrix",
    "vector",
    "probability",
    "function",
    "geometry",
    "polynomial",
    "fraction",
    "integer",
    "logarithm",
    "solve",
)


def extract(meta):
    import pyarrow.parquet as pq
    path = X / meta["source"].split("/")[-1] / meta["path"]
    if sha(path) != meta["sha"]:
        raise ValueError("drift")
    if path.suffix == ".gz":
        with gzip.open(path) as f:
            for i, r in enumerate(map(json.loads, f)):
                m = r["metadata"]
                if m.get("license") not in LICENSES or not all(
                    m.get(k) for k in ["url", "author", "book_url"]
                ):
                    continue
                text = r["text"].strip()
                if not 900 <= len(text) <= 100000 or sum(w in text.lower() for w in CUES) < 4:
                    continue
                if not re.search(r"(?i)example|solution|proof|exercise", text):
                    continue
                yield str(i), text, ""
    elif path.suffix == ".parquet":
        f = pq.ParquetFile(path)
        for i, r in enumerate(r for b in f.iter_batches(1024, use_threads=False) for r in b.to_pylist()):
            q = r.get("question") or r.get("problem")
            a = r.get("answer") or r.get("generated_solution")
            if q and a and 30 <= len(q) <= 4096 and 40 <= len(a) <= 12000:
                yield str(i), q, a
    elif path.name == "set.mm":
        # Retain complete raw segments at trivia boundaries. No validity claim.
        for i, text in enumerate(path.read_text().split("\n\n")):
            if 96 <= len(text) <= 48000:
                yield str(i), text, ""
    else:
        with tarfile.open(path, "r|gz") as tf:
            for f in tf:
                rel = f.name.partition("/")[2]
                if (
                    rel.startswith("src/")
                    and rel.endswith((".agda", ".jl"))
                    and f.isfile()
                    and 256 <= f.size <= 300000
                    and not SKIP.search(rel)
                ):
                    yield rel, tf.extractfile(f).read().decode(), ""


def part(item):
    j, rec = item
    check()
    c = Counter()
    tok = tokenizer()

    def eligible():
        for i, q, a in extract(rec):
            c["selected"] += 1
            s = q + " " + a
            if BLOCK.search(s) or RISK.search(s) or ("@" in s and EMAIL.search(s)):
                c["excluded"] += 1
                continue
            yield i, q, a

    idx = OUT / f"{j}.idx"
    with idx.open("x") as f:
        for batch in batches(eligible(), 256):
            check()
            enc = tok.encode_batch_fast([s for _, q, a in batch for s in (q, a)])
            for (i, q, a), x, y in zip(batch, enc[::2], enc[1::2], strict=True):
                sketch = signature(norm(q).lower().encode()) if not a and len(q) > 512 else []
                print(json.dumps([digest(norm(q)), i, len(x.ids), len(y.ids), sketch]), file=f)
    return rec["source"], idx, c


def main():
    check()
    OUT.mkdir(mode=0o700)
    items = [
        m
        for m in map(json.loads, (E / "explanations.jsonl").read_text().splitlines())
        if m["path"].endswith((".gz", ".parquet"))
    ]
    for line in (HERE / "mathlib_extra.lock").read_text().splitlines():
        repo, rev, h, path = line.split()
        items.append(dict(source="formal/" + ".", path=path, sha=h, repo=repo))
    seen = set()
    near_idx = {}
    gsm = X / "survey2/14.idx"
    with gsm.open() as f:
        seen.update(l.split()[0] for l in f)
    results = []
    with ProcessPoolExecutor(8) as pool:
        for j, (name, idx, c) in enumerate(pool.map(part, enumerate(items))):
            with idx.open() as f, (OUT / f"{j}.keep").open("x") as out:
                for uid, i, n, m, s in map(json.loads, f):
                    if uid in seen:
                        c["exact"] += 1
                        continue
                    sample = set(s)
                    keys = list(combinations(s[:8], 2))
                    if any(near(sample, other) for k in keys for other in near_idx.get(k, [])):
                        c["near"] += 1
                        continue
                    seen.add(uid)
                    for k in keys:
                        near_idx.setdefault(k, []).append(sample)
                    print(i, uid, n, m, file=out)
                    c.update(kept=1, prompt_or_text=n, answer=m)
            rec = items[j]
            results.append(
                dict(
                    source=rec.get("repo", name), path=rec["path"], counts=c, sha=sha(OUT / f"{j}.keep")
                )
            )
    print(json.dumps(results))


if __name__ == "__main__":
    main()
