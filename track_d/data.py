"""Project train traces only. Select a prefix guaranteed disjoint from C21 reserves."""
import collections
import gzip
import hashlib
import json
import re
import subprocess

from scripts.mathlib_dataset import norm, split_of
from .control import ROOT, SHARED, atomic, blocked, start
from .verify import PACKAGES

MATHLIB = PACKAGES/'mathlib'
REV = '0c200c9b54fe785fbaeea52be8f47c60245788bc'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def eligible():
    # C21 takes the first 1540 of a SUBSET of these paths in this exact ordering.
    # Subset rank cannot exceed global rank. No reserve source or trace is opened.
    tree = subprocess.check_output(['git','-C',MATHLIB,'ls-tree','-r','--name-only','-z',REV,'Mathlib'])
    train = [s for s in tree.decode().split('\0') if s.endswith('.lean') and split_of(s)=='train']
    return sorted(train,key=lambda s: sha(('C21'+s).encode()))[:1540]


def overlap_index(dev):
    sets = [set(norm(row['goal']).split()) for row in dev]
    index = collections.defaultdict(list)
    for i, words in enumerate(sets):
        for word in words:
            index[word].append(i)

    def overlaps(g):
        words = set(norm(g).split())
        # Every match at 0.9 must intersect this prefix, even if the other set is smaller.
        prefix = sorted(words, key=lambda w: len(index.get(w, ())))[:len(words)//10+1]
        candidates = {i for w in prefix for i in index.get(w, ())}
        return any(10*len(words & sets[i]) >= 9*len(words | sets[i]) for i in candidates
                   if 9*len(words) <= 10*len(sets[i]) and 9*len(sets[i]) <= 10*len(words))
    return overlaps


def main():
    start()
    devfile = SHARED/'mathlib_ds/dev_theorems.jsonl'
    dev = sorted([json.loads(s) for s in devfile.read_text().splitlines()],
                 key=lambda x: sha(json.dumps(x,sort_keys=True).encode()))
    if any(split_of(r['file']) != 'dev' for r in dev):
        raise ValueError('split mismatch')
    overlaps = overlap_index(dev)
    counts = collections.Counter()
    selected = []
    seen = set()
    rows = []
    for rel in eligible():
        if blocked():
            raise SystemExit('blocked')
        path = SHARED/'traces'/(rel.replace('/', '__')+'.json.gz')
        if not path.exists():
            counts['missing'] += 1
            continue
        raw = path.read_bytes()
        trace = json.loads(gzip.decompress(raw))
        if trace['file'] != rel:
            raise ValueError(rel)
        if trace['errors']:
            counts['file_errors'] += 1
            continue
        selected.append([rel,sha(raw)])
        for t in trace['tactics']:
            g, a = t['goals'], t['tactic'].strip()
            counts['raw'] += 1
            pair = (norm(g),a)
            if not g or not a or re.search(r'\b(sorry|admit|native_decide|axiom|run_tac)\b', a):
                counts['invalid'] += 1
            elif pair in seen:
                counts['duplicate'] += 1
            elif overlaps(g):
                counts['dev_overlap'] += 1
            else:
                seen.add(pair)
                rows.append((g,a))
    lens = sorted(len(g.encode())+len(a.encode())+2 for g,a in rows)
    stats = dict(version=1, revision=REV, dev_sha=sha(devfile.read_bytes()), dev=len(dev),
                 files=len(selected), counts=dict(counts), pairs=len(rows), bytes_with_delimiters=sum(lens),
                 p50=lens[len(lens)//2], p95=lens[int(.95*len(lens))], fits_256=sum(i<=256 for i in lens))
    data = json.dumps(rows, ensure_ascii=False)
    stats['pairs_sha256'] = sha(data.encode())
    print(stats)
    atomic(ROOT/'pairs.json',data)
    atomic(ROOT/'trace_manifest.json',json.dumps(dict(stats, inputs=selected)))
    atomic(ROOT/'data_summary.json',json.dumps(stats,indent=2))


if __name__ == '__main__':
    main()
