"""Preserve private path/blob/token spans for the approved source files."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import argparse
import json
from pathlib import Path
import time

import numpy as np
from .allowlist import sources
from .pack import EOS, tokenizer
from .corpus import batches, sha


def build(manifest, repo, tok_path, out):
    tok = tokenizer(tok_path)
    out.mkdir(mode=0o700)
    start = time.monotonic()
    total = size = count = notices = 0
    with (out/'library.bin').open('xb') as f, (out/'library.jsonl').open('x') as idx:
        for batch in batches(sources(manifest, repo), 64):
            enc = tok.encode_batch_fast([s for _, _, s in batch])
            for (path, oid, text), code in zip(batch, enc):
                ids = code.ids
                if tok.decode(ids) != text:
                    raise ValueError('roundtrip')
                size += len(text.encode())
                count += 1
                notices += int('Apache' in text[:1024])
                print(json.dumps(dict(path=path, blob=oid, offset=total, tokens=len(ids))), file=idx)
                np.asarray([*ids, EOS], dtype='<u2').tofile(f)
                total += len(ids)+1
    print(json.dumps(dict(files=count, bytes=size, content=total-count, apache_headers=notices,
                          seconds=time.monotonic()-start, sha=sha(out/'library.bin'),
                          index=sha(out/'library.jsonl'))))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('manifest', 'repo', 'tok_path', 'out'):
        p.add_argument(name, type=Path)
    build(**vars(p.parse_args()))
