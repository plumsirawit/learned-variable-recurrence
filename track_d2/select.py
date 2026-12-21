"""Build a private indexed subset. This is a candidate pool, never a training release."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from .audit import tier
from .corpus import sha

FLAGS = re.compile(rb'\b(?:imo|aime|amc\s?1[02]|usamo|putnam|olympiad|lean|mathlib\d*|'
                   rb'mini[ -]?f2f|proofnet|deepseek[ -]?prover|math[ -]?500|gsm8k|'
                   rb'formal[ -]?math|goedel[ -]?prover)\b', re.I)


def select(item):
    root, key, group, record = item
    path = root/'prose'/record['file']
    if sha(path) != record['sha'] or sha(path.with_suffix('.idx')) != record['idx']:
        raise ValueError('encoded source drift')
    out = []
    blocked = Counter()
    with (root/'screen2'/(key+'.text')).open('rb') as f, path.with_suffix('.idx').open() as idx:
        for r, line in zip(group, idx, strict=True):
            uid, offset, length = line.split()
            if uid != r['id']:
                raise ValueError('index mismatch')
            f.seek(r['offset'])
            raw = f.read(r['size'])
            if sha256(b' '.join(raw.lower().split())).hexdigest() != r['digest']:
                raise ValueError('text drift')
            if tier(raw) != 'proof_cues':
                continue
            if FLAGS.search(raw):
                blocked['markers'] += 1
                blocked['marker_tokens'] += int(length)
            else:
                out.append(dict(id=uid, offset=int(offset), tokens=int(length), reference=r['digest']))
    return path.name, out, blocked


def build(root):
    logs = list(map(json.loads, (root/'prose.log').read_text().splitlines()))
    total = logs.pop()
    if sha(root/'screen2/kept.jsonl') != total['manifest']:
        raise ValueError('wrong manifest')
    records = {r['file']: r for r in logs}
    groups = {}
    with (root/'screen2/kept.jsonl').open() as f:
        for r in map(json.loads, f):
            groups.setdefault(r['shard'], []).append(r)
    seen = set()
    stats = Counter()
    target = root/'candidates.jsonl'
    with ProcessPoolExecutor(max_workers=12) as pool, target.open('x') as output:
        for name, rows, blocked in pool.map(select, [
                (root, k, v, records[k+'.text.bin']) for k, v in groups.items()]):
            stats.update(blocked)
            with (root/'prose'/name).open('rb') as f:
                for r in rows:
                    f.seek(r['offset']*2)
                    raw = f.read(2*r['tokens'])
                    blocks = [sha256(raw[i:i+4096]).digest() for i in range(0, len(raw)-4095, 4096)]
                    if len(set(blocks)) < len(blocks) or any(b in seen for b in blocks):
                        stats['duplicate_docs'] += 1
                        stats['duplicate_doc_tokens'] += r['tokens']
                        continue
                    seen.update(blocks)
                    stats['rows'] += 1
                    stats['tokens'] += r['tokens']
                    print(json.dumps(dict(r, file=name)), file=output)
    print(json.dumps(dict(stats, full_blocks=len(seen), sha=sha(target))))


if __name__ == '__main__':
    build(Path(sys.argv[1]))
