"""Parallel per-shard extraction followed by stable global deduplication."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import argparse
import collections
import itertools
import json
import time
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

import numpy as np

from .corpus import papers, HERE, sha


def signature(raw):
    # Bottom-k sample of normalized overlapping 16-byte windows. Work in uint64.
    a = np.lib.stride_tricks.sliding_window_view(
        np.frombuffer(raw, 'u1'), 8).view('<u8')[:, 0]
    x = (a[:-8] * np.uint64(0x9e3779b97f4a7c15)) ^ a[8:]
    x ^= x >> 30
    x *= np.uint64(0xbf58476d1ce4e5b9)
    x ^= x >> 27
    x *= np.uint64(0x94d049bb133111eb)
    x ^= x >> 31
    k = min(512, len(x))
    while k < len(x):
        x.partition(k)
        low = np.unique(x[:k])
        if len(low) >= 256:
            return low[:256].tolist()
        k = min(k*2, len(x))
    return np.unique(x)[:256].tolist()


def near(a, b):
    # Estimate Jaccard on the lowest 256 *union* hashes.
    if len(a & b) < 205:
        return False
    union = sorted(a | b)[:256]
    return sum(x in a and x in b for x in union) >= .80 * len(union)


def scan(item):
    path, dest = item
    counts = collections.Counter()
    start = time.monotonic()
    with (dest / (path.name + '.text')).open('xb') as data, (dest / (path.name + '.idx')).open('x') as idx:
        for meta, text in papers(path, counts):
            raw = text.encode()
            norm = b' '.join(raw.lower().split())
            if len(norm) < 1000:
                counts['empty'] += 1
                continue
            sig = signature(norm)
            if len(sig) < 256:
                counts['low_diversity'] += 1
                continue
            meta.update(offset=data.tell(), size=len(raw), digest=sha256(norm).hexdigest(),
                        shard=path.name, sketch=sig)
            data.write(raw)
            print(json.dumps(meta), file=idx)
            counts['candidates'] += 1
            counts['bytes'] += len(raw)
    print(path.name, dict(counts), round(time.monotonic()-start, 2), flush=True)
    return counts


def dedup(paths, dest):
    index = collections.defaultdict(list)
    seen = set()
    identifiers = set()
    licenses = collections.Counter()
    counts = collections.Counter()
    with (dest / 'kept.jsonl').open('x') as out:
        for path in paths:
            with (dest / (path.name + '.idx')).open() as f:
                for row in map(json.loads, f):
                    if row['digest'] in seen or row['id'] in identifiers:
                        counts['exact_or_id'] += 1
                        continue
                    sketch = row.pop('sketch')
                    keys = list(itertools.combinations(sketch[:8], 2))
                    sig = set(sketch)
                    if any(near(sig, s) for key in keys for s in index[key]):
                        counts['near'] += 1
                        continue
                    for key in keys:
                        index[key].append(sig)
                    seen.add(row['digest'])
                    identifiers.add(row['id'])
                    licenses[row['license']] += 1
                    print(json.dumps(row), file=out)
                    counts['kept'] += 1
                    counts['retained_bytes'] += row['size']
    return dict(counts, licenses=licenses, manifest_sha=sha(dest / 'kept.jsonl'))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('papers', type=Path)
    p.add_argument('dest', type=Path)
    a = p.parse_args()
    paths = [a.papers / line.split()[1] for line in (HERE / 'papers.sha256').read_text().splitlines()]
    a.dest.mkdir(mode=0o700)
    with ProcessPoolExecutor(max_workers=22) as pool:
        counts = sum(pool.map(scan, [(path, a.dest) for path in paths]), collections.Counter())
    print(json.dumps(dict(counts, **dedup(paths, a.dest))))
