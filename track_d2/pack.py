"""Separate screened Lean state actions and quarantined prose. Little-endian uint16."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import argparse
import collections
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import time

import numpy as np
from tokenizers import Tokenizer

from .corpus import pairs, batches, sha

TOK = '8cf7330ec02f36e2e8ad33237feff2dd813b2ddc2798475f08d685bfd552e861'
BOS, RESPONSE, EOS, PAD = range(16380, 16384)


def tokenizer(path):
    raise RuntimeError("Pre-F2 tokenizer quarantined")
    if sha(path) != TOK:
        raise ValueError('tokenizer identity')
    return Tokenizer.from_file(str(path))


def encode_example(tok, prompt, target, context):
    # Caller supplies a complete proof, a state-action, or an explicitly labelled segment.
    # Never truncate targets or cross an SFT example boundary.
    x, y = tok.encode(prompt).ids, tok.encode(target).ids
    if not y or len(x) + len(y) + 2 > context:
        return None
    return [BOS, *x, RESPONSE, *y, EOS]


def formal(path, tok_path, dest):
    tok = tokenizer(tok_path)
    rows = pairs(path)
    c = collections.Counter()
    start = time.monotonic()
    with (dest / 'actions.bin').open('xb') as data, (dest / 'actions.idx').open('x') as idx:
        for batch in batches(enumerate(rows), 512):
            enc = tok.encode_batch_fast([s for _, pair in batch for s in pair])
            values = []
            for (i, _), x, y in zip(batch, enc[::2], enc[1::2]):
                a, b = x.ids, y.ids
                n = len(a)+len(b)+3
                c['content'] += n-3
                c['action_tokens'] += len(b)
                c['fit2048'] += int(n-1 <= 2048)
                c['fit4096'] += int(n-1 <= 4096)
                print(i, c['positions'], n, len(b), file=idx)
                c['positions'] += n
                values.extend([BOS, *a, RESPONSE, *b, EOS])
            np.asarray(values, dtype='<u2').tofile(data)
    print(json.dumps(dict(c, rows=len(rows), seconds=time.monotonic()-start,
                          sha=sha(dest / 'actions.bin'), index=sha(dest / 'actions.idx'))))


def prose_shard(args):
    path, tok_path, dest, rows = args
    tok = tokenizer(tok_path)
    count = 0
    out = dest / (path.name + '.bin')
    start = time.monotonic()
    with path.open('rb') as src, out.open('xb') as f, out.with_suffix('.idx').open('x') as idx:
        for batch in batches(rows, 32):
            texts = []
            for r in batch:
                src.seek(r['offset'])
                text = src.read(r['size'])
                if len(text) != r['size']:
                    raise ValueError('truncated text')
                import hashlib
                if hashlib.sha256(b' '.join(text.lower().split())).hexdigest() != r['digest']:
                    raise ValueError('text mismatch')
                texts.append(text.decode())
            for r, enc in zip(batch, tok.encode_batch_fast(texts)):
                ids = enc.ids
                print(r['id'], count, len(ids), file=idx)
                np.asarray([*ids, EOS], dtype='<u2').tofile(f)
                count += len(ids)+1
    record = dict(file=out.name, sha=sha(out), idx=sha(out.with_suffix('.idx')),
                  content=count-len(rows), documents=len(rows), seconds=time.monotonic()-start)
    print(json.dumps(record), flush=True)
    return record


def prose(path, tok_path, dest):
    groups = collections.defaultdict(list)
    with (path / 'kept.jsonl').open() as f:
        for r in map(json.loads, f):
            groups[r['shard']].append(r)
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=22) as pool:
        stats = list(pool.map(prose_shard, [(path / (k+'.text'), tok_path, dest, v)
                                             for k, v in groups.items()]))
    print(json.dumps(dict(content=sum(r['content'] for r in stats),
                          documents=sum(r['documents'] for r in stats), seconds=time.monotonic()-start,
                          manifest=sha(path / 'kept.jsonl'), tokenizer=TOK)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=('formal', 'prose'))
    for name in ('source', 'tok', 'dest'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    a.dest.mkdir(mode=0o700)
    (formal if a.mode == 'formal' else prose)(a.source, a.tok, a.dest)
