"""Build private candidate shards. No external paper is proof supervision."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path
import re
import time

import numpy as np
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders

HERE = Path(__file__).parent
PAIRS = '72e4df3a3ba7e52e2984179a5d7297513ecdd2ce611a46c531f7d0621a276bd6'
LICENSES = {f'Creative Commons - Attribution - https://creativecommons.org/licenses/by/{v}/'
            for v in ['3.0', '4.0']}
LICENSES.add('Creative Commons Zero - Public Domain - https://creativecommons.org/publicdomain/zero/1.0/')
BLOCK = (b'minif2f', b'mini-f2f', b'putnambench', b'putnam competition', b'mathlib',
         b'math olympiad', b'mathematical olympiad', b'leanprover', b'lean 4', b'lean4',
         b'proofnet', b'proofwidgets', b'formalwith', b'\xef\xbf\xbd', b'\x00')
CUES = (b'theorem', b'lemma ', b' proof', b'proposition ', b'corollary', b'algorithm',
        b'equation', b'inequality', b'approximation', b'optimization', b'gradient')
EMAIL = re.compile(r'[\w.+-]{1,128}@[\w.-]{1,128}\.[A-Za-z]{2,}')


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def pairs(path):
    if sha(path) != PAIRS:
        raise ValueError('not screened D1 v2')
    return json.loads(path.read_bytes())


def papers(path, counts):
    pins = dict(line.split()[::-1] for line in (HERE / 'papers.sha256').read_text().splitlines())
    if sha(path) != pins[path.name]:
        raise ValueError('snapshot mismatch')
    with gzip.open(path) as f:
        for i, line in enumerate(f):
            row = json.loads(line)
            meta = row['metadata']
            counts['rows'] += 1
            if (meta.get('license') not in LICENSES or not meta.get('authors')
                    or meta.get('url') != 'https://arxiv.org/abs/' + row['id']):
                counts['rights_or_attribution'] += 1
                continue
            text = row['text'].strip()
            if not 4000 <= len(text) <= 500000:
                counts['length'] += 1
                continue
            raw = text.encode().lower()
            if any(marker in raw for marker in BLOCK):
                counts['exclusion'] += 1
                continue
            if sum(cue in raw for cue in CUES) < 2 or raw.count(b' ') < len(raw) // 20:
                counts['quality'] += 1
                continue
            if '@' in text:
                text = EMAIL.sub('[email]', text)
            yield dict(id=row['id'], created=row['created'], url=meta['url'],
                       license=meta['license'], authors=meta['authors'], line=i), text


def batches(seq, n):
    import itertools
    it = iter(seq)
    while batch := list(itertools.islice(it, n)):
        yield batch


def train(args):
    raise RuntimeError("Pre-F2 tokenizer quarantined")
    goals = pairs(args.pairs)
    sample = []
    hold = []
    for i, (goal, action) in enumerate(goals):
        if i % 11 == 0:
            hold.append(goal + '\n' + action)
        elif i % 7 == 0:
            sample.extend((goal, action))
    # Hold out prose documents by ID, cap each contribution.
    prose = []
    for meta, text in papers(args.paper, collections.Counter()):
        if len(prose) >= 256 and len(sample) >= 69700:
            break
        (prose if int(hashlib.sha256(meta['id'].encode()).hexdigest(), 16) % 4 == 0
         else sample).append(text[:12000])
    args.out.mkdir(mode=0o700)
    for vocab in [8192, 16384, 32768]:
        start = time.monotonic()
        tok = Tokenizer(models.BPE())
        tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        tok.decoder = decoders.ByteLevel()
        # Four out-of-band control IDs. Literal control-like text must stay ordinary text.
        tok.train_from_iterator(sample, trainers.BpeTrainer(
            vocab_size=vocab-4, initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
            show_progress=False, min_frequency=2))
        path = args.out / f'{vocab}.json'
        tok.save(str(path))
        stats = dict(vocab=vocab, learned=tok.get_vocab_size(), sha=sha(path),
                     fit_s=time.monotonic()-start, train_strings=len(sample))
        for name, texts in [('formal', hold), ('prose', prose)]:
            start = time.monotonic()
            enc = tok.encode_batch(texts)
            seconds = time.monotonic()-start
            sizes = np.array([len(x.ids) for x in enc])
            if any(tok.decode(x.ids) != s for x, s in zip(enc, texts)):
                raise ValueError('roundtrip failure')
            stats[name] = dict(rows=len(enc), bytes=sum(len(s.encode()) for s in texts),
                               tokens=int(sizes.sum()), per_s=round(sizes.sum()/seconds),
                               p95=int(np.percentile(sizes, 95)), fit2048=int(sum(sizes+2 <= 2048)),
                               fit4096=int(sum(sizes+2 <= 4096)))
        print(json.dumps(stats), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ['pairs', 'paper', 'out']:
        p.add_argument(name, type=Path)
    train(p.parse_args())
