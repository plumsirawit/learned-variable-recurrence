"""Require agreement with the separate abstract catalog's full-text license field."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json

from .corpus import HERE, LICENSES, sha
from .frontier import W, ROOT, check
from .select import FLAGS

CATALOG = "3f3208b7908ac5d78ab8419a0c3fc57a8982d8538cbb03849618463d28904d96"
SHORTLIST = "79aa86cd35d5bda620c14c5762f814df12c0a0843748dbb8b0a3987eba557927"
EXCLUDE = (
    b"all rights reserved",
    b"not for redistribution",
    b"noncommercial",
    b"no derivatives",
    b"personal use only",
    b"creative commons attribution-non",
    b"cc by-nc",
    b"cc-by-nc",
    b"cc by-sa",
    b"cc-by-sa",
    b"cc by-nd",
    b"cc-by-nd",
    b"cryptanalysis",
    b"cryptographic",
    b"public-key",
    b"ciphertext",
    b"ransomware",
    b"social security number",
    b"date of birth",
    b"phone number",
    b"passwords",
    b"pass@",
    b"math competition",
    b"putnam",
    b"minif2f",
    b"lean4",
    b"proofnet",
)


def catalog(item):
    ids, line = item
    h, file = line.split()
    path = W / "metadata" / file
    if sha(path) != h:
        raise ValueError("catalog drift")
    selected = {}
    with gzip.open(path) as f:
        for i, record in enumerate(map(json.loads, f)):
            uid = record["id"]
            if uid in ids:
                meta = record["metadata"]
                selected[uid] = (meta.get("full_text_license"), meta.get("url"), file, i)
    return selected


def screen(item):
    name, rows = item
    counts = Counter()
    licenses = Counter()
    idx = W / "papers" / name
    with (ROOT / "screen2" / (name + ".text")).open("rb") as f, idx.open("x") as out:
        for r in rows:
            f.seek(r["offset"])
            raw = f.read(r["size"])
            low = raw.lower()
            if sha256(b" ".join(low.split())).hexdigest() != r["digest"]:
                raise ValueError("content drift")
            if any(k in low for k in EXCLUDE) or FLAGS.search(raw):
                counts["risk"] += 1
                continue
            # Keep papers with multiple proof/discussion markers and usable text flow.
            lines = [x.strip() for x in low.splitlines() if x.strip()]
            if (
                len(lines) < 20
                or sum(map(len, set(lines))) < len(raw) * 0.7
                or max(map(len, lines)) > 15000
                or low.count(b"[email]") > 12
                or low.count(b"\xef\xbf\xbd")
                or low.count(b"\\begin{document}") > 1
            ):
                counts["quality"] += 1
                continue
            counts["kept"] += 1
            counts["bytes"] += len(raw)
            licenses[r["license"]] += 1
            print(json.dumps(r), file=out)
    return counts, licenses, sha(idx)


def audit():
    check()
    (W / "papers").mkdir(mode=0o700)
    p = ROOT / "candidates.jsonl"
    m = ROOT / "screen2/kept.jsonl"
    if sha(p) != SHORTLIST or sha(m) != CATALOG:
        raise ValueError("input drift")
    with p.open() as f:
        ids = {r["id"]: r["reference"] for r in map(json.loads, f)}
    lines = (HERE / "abstracts.sha256").read_text().splitlines()
    ref = {}
    with ProcessPoolExecutor(4) as pool:
        for records in pool.map(catalog, [(set(ids), line) for line in lines]):
            if ref.keys() & records.keys():
                raise ValueError("duplicate ID")
            ref.update(records)
    counts = Counter()
    licenses = Counter()
    groups = defaultdict(list)
    with m.open() as src:
        for row in map(json.loads, src):
            uid = row["id"]
            if uid not in ids:
                continue
            if row["digest"] != ids.pop(uid):
                raise ValueError("join mismatch")
            if uid not in ref:
                counts["missing"] += 1
                continue
            lic, url, part, line = ref[uid]
            if lic not in LICENSES or lic != row["license"] or url != row["url"] or not row["authors"]:
                counts["conflict"] += 1
                continue
            groups[row["shard"]].append(dict(row, metadata_file=part, metadata_line=line))
    if ids:
        raise ValueError("unmatched")
    index = {}
    with ProcessPoolExecutor(12) as pool:
        for key, (stats, terms, h) in zip(groups, pool.map(screen, groups.items()), strict=True):
            counts.update(stats)
            licenses.update(terms)
            index[key] = h
    print(json.dumps(dict(stats=counts, licenses=licenses, shards=index)))


if __name__ == "__main__":
    audit()
