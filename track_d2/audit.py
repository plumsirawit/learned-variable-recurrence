"""Reconcile private row provenance with encoded spans and exact aligned block counts."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import numpy as np

from .corpus import sha
from .pack import EOS


def tier(raw):
    text = raw.lower()
    proofs = text.count(b'proof')
    names = sum(text.count(x) for x in (b'theorem', b'lemma ', b'corollary', b'proposition '))
    if proofs >= 3 and names >= 5:
        return 'proof_cues'
    if names >= 2 or proofs >= 2 or text.count(b'algorithm') >= 5:
        return 'methods_cues'
    return 'other_stem'


def check(item):
    root, key, rows, record = item
    binary = root/'prose'/record['file']
    idx = binary.with_suffix('.idx')
    if sha(binary) != record['sha'] or sha(idx) != record['idx']:
        raise ValueError('shard drift')
    tokens = np.memmap(binary, dtype='<u2', mode='r')
    pos = 0
    counts = Counter()
    with idx.open() as spans, (root/'screen2'/(key+'.text')).open('rb') as f:
        for row, line in zip(rows, spans, strict=True):
            uid, off, length = line.split()
            n = int(length)
            if uid != row['id'] or int(off) != pos or tokens[pos+n] != EOS:
                raise ValueError('broken record')
            f.seek(row['offset'])
            kind = tier(f.read(row['size']))
            counts[kind+'_rows'] += 1
            counts[kind+'_tokens'] += n
            pos += n+1
    if len(tokens) != pos or pos != record['content']+record['documents']:
        raise ValueError('length mismatch')
    return counts


def audit(root):
    records = list(map(json.loads, (root/'prose.log').read_text().splitlines()))
    total = records.pop()
    if sha(root/'screen2/kept.jsonl') != total['manifest']:
        raise ValueError('wrong parents')
    groups = {}
    with (root/'screen2/kept.jsonl').open() as f:
        for row in map(json.loads, f):
            groups.setdefault(row['shard'], []).append(row)
    files = {r['file']: r for r in records}
    if set(files) != {k+'.text.bin' for k in groups} or len(files) != len(records):
        raise ValueError('missing or repeated shard')
    with ProcessPoolExecutor(max_workers=12) as pool:
        counts = sum(pool.map(check, [(root, k, v, files[k+'.text.bin']) for k, v in groups.items()]), Counter())
    if sum(v for k, v in counts.items() if k.endswith('_tokens')) != total['content']:
        raise ValueError('supply mismatch')
    seen = set()
    start = time.monotonic()
    for name in sorted(files):
        with (root/'prose'/name).open('rb') as f:
            while block := f.read(4096):
                if len(block) == 4096:
                    counts['blocks'] += 1
                    seen.add(sha256(block).digest())
    counts['distinct_blocks'] = len(seen)
    print(json.dumps(dict(counts, read_hash_s=time.monotonic()-start)))


if __name__ == '__main__':
    audit(Path(sys.argv[1]))
