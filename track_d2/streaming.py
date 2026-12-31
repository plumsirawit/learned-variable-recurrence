"""Materialize an auditable shuffled candidate stream, for throughput only."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import time

from .corpus import sha
from .pack import EOS


def materialize(root):
    t0 = time.monotonic()
    evidence = Path(__file__).resolve().parents[1]/'reports/track_d2/evidence'
    facts = json.loads((evidence/'selection.json').read_text())
    if sha(root/'candidates.jsonl') != facts['sha']:
        raise ValueError('candidate drift')
    with (root/'candidates.jsonl').open() as f:
        rows = sorted(map(json.loads, f), key=lambda r: hashlib.sha256(('D2-29/'+r['id']).encode()).digest())
    shards = list(map(json.loads, (evidence/'prose.jsonl').read_text().splitlines()))[:-1]
    with ExitStack() as stack:
        files = {}
        for shard in shards:
            path = root/'prose'/shard['file']
            if sha(path) != shard['sha']:
                raise ValueError('input drift')
            files[path.name] = stack.enter_context(path.open('rb'))
        start = time.monotonic()
        target = root/'candidate-only.bin'
        count = 0
        with target.open('xb') as data, target.with_suffix('.idx').open('x') as index:
            for r in rows:
                f = files[r['file']]
                f.seek(r['offset']*2)
                n = r['tokens']+1
                buf = f.read(2*n)
                if len(buf) != 2*n or int.from_bytes(buf[-2:], 'little') != EOS:
                    raise ValueError('bad document boundary')
                data.write(buf)
                print(r['id'], count, n, file=index)
                count += n
        seconds = time.monotonic()-start
    if count-len(rows) != facts['tokens']:
        raise ValueError('count mismatch')
    output, idx = sha(target), sha(target.with_suffix('.idx'))
    print(json.dumps(dict(positions=count, content=count-len(rows), seconds=seconds,
                          positions_s=count/seconds, with_hash_s=time.monotonic()-t0,
                          sha=output, index=idx)))


if __name__ == '__main__':
    materialize(Path(sys.argv[1]))
