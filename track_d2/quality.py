"""Stratified, train-side paper audit and private statement overlap keys."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import re
import unicodedata

from .bpe import evidence, rows
from .frontier import W, ROOT, digest, check, NAME
from .corpus import sha, EMAIL
from .views import docs


def paper(k):
    check()
    path = W / "papers" / k
    if sha(path) != evidence("rights")["shards"][k]:
        raise ValueError("unknown catalog")
    buckets = defaultdict(list)
    stats = Counter()
    with path.open() as f, (ROOT / "screen2" / (k + ".text")).open("rb") as data:
        for r in map(json.loads, f):
            data.seek(r["offset"])
            text = data.read(r["size"]).decode()
            low = text.lower()
            era = int(r["created"][:4])
            lic = r["license"].split("/")[-2]
            scores = [
                sum(low.count(w) for w in words)
                for words in [
                    ("algebra", "group", "ring ", "field "),
                    ("measure", "integral", "continuous", "manifold"),
                    ("graph", "algorithm", "discrete", "matrix"),
                    ("probability", "estimator", "statistic", "distribution"),
                ]
            ]
            subject = (
                ["algebra", "analysis", "discrete", "probability"][scores.index(max(scores))]
                if max(scores) > 5
                else "other"
            )
            label = f"{lic}/{min(2020,era//10*10)}/{subject}"
            stats[subject] += 1
            if "@" in text and EMAIL.search(text):
                stats["residual_email"] += 1
            if len(re.findall(r"(?i)\b(?:theorem|lemma|corollary|proposition)\b", text)) < 5:
                stats["weak_word_boundary"] += 1
            if not re.search(r"[=≤≥∑∫∀∃]|\\[a-z]{2,}", text):
                stats["no_formula_cue"] += 1
            # Keep row identity and snippet private. Prefer windows around proof text.
            start = max(0, low.find("proof", len(text) // 4))
            buckets[label].append((digest(r["id"]), text[start : start + 180]))
    return stats, {k: min(v) for k, v in buckets.items()}


def key(s):
    return digest(" ".join(unicodedata.normalize("NFKC", s).casefold().split()))


def fingerprints():
    # Only permitted training statements and exact formatted prompts. Custodians
    # compare their own keys on their side. No held-out input is accepted here.
    index = defaultdict(set)
    counts = Counter()
    for group in ["sft", "dense"]:
        for _, d, _ in docs(group):
            counts["header" if "apache" in d["raw"][:1024].lower() else "no_header"] += 1
            for r in d["decls"]:
                index[key(r["head"][NAME.match(r["head"]).end(1) :])].add((group, r["id"]))
    for uid, kind, prompt, answer in rows("simple"):
        index[key(prompt)].add((kind, uid))
    for r in rows("dense"):
        index[key(r["text"])].add(("dense_text", r["parent"]))
    path = W / "training.keys"
    with path.open("x") as f:
        for h, parents in sorted(index.items()):
            roles = {k for k, p in parents}
            if {"dense", "sft"} <= roles:
                counts["normalized_shared"] += 1
            print(h, json.dumps(sorted(parents)), file=f)
    return dict(counts, keys=len(index), sha=sha(path))


def main():
    buckets = defaultdict(list)
    stats = Counter()
    with ProcessPoolExecutor(18) as pool:
        for counts, subset in pool.map(paper, sorted(evidence("rights")["shards"])):
            stats.update(counts)
            for k, row in subset.items():
                buckets[k].append(row)
    with (W / "qa.jsonl").open("x") as f:
        for k, v in sorted(buckets.items()):
            print(json.dumps((k, *min(v)), ensure_ascii=False), file=f)
    print(json.dumps(dict(papers=stats, strata=len(buckets), keys=fingerprints())))


if __name__ == "__main__":
    main()
