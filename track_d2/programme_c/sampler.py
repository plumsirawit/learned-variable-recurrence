"""Deterministic four-pass Science order. No training entry point."""
from hashlib import sha256
import numpy as np
from ..cpu_budget import require


def order(n, seed, epoch):
    """API epochs are zero-based. Science pass numbers are interpreted as 1..4."""
    require(n > 0 and 0 <= epoch < 4 and seed >= 0)
    gen = np.random.Generator(np.random.PCG64(seed * 1000 + epoch + 1))
    return gen.permutation(n).tolist()


def stream(lengths, seed, cursor=0):
    """Resume at a global update. Delay dropping the partial batch until the final pass."""
    n = len(lengths)
    require(n and type(cursor) is int and 0 <= cursor <= (4*n)//64)
    start = 64 * cursor
    carry = []
    for epoch in range(start // n, 4):
        ids = order(n, seed, epoch)[max(0, start - epoch*n):]
        ids = carry + ids
        stop = len(ids) - len(ids)%64
        for j in range(0,stop,64):
            yield sorted(ids[j:j+64], key=lengths.__getitem__)
        carry = ids[stop:]


def measure(rows):
    lengths = [min(1200,len(g))+len(t)+2 for g,t in rows]
    labels = [len(t)+1 for _,t in rows]
    result = {}
    for seed in (1,2):
        digest = sha256()
        raw = useful = padded = targets = steps = 0
        for ids in stream(lengths,seed):
            digest.update(np.asarray(ids,dtype="<i8").tobytes())
            raw += lengths[ids[-1]]*64
            padded += sum(lengths[i]*8 for i in ids[7::8])
            useful += sum(lengths[i] for i in ids)
            targets += sum(labels[i] for i in ids)
            steps += 1
        result[str(seed)] = dict(steps=steps, dropped=4*len(rows)-64*steps, sha256=digest.hexdigest(),
                                 nonpad=useful, full64=raw, micro8=padded, supervised=targets)
    return dict(numpy=np.__version__, order="PCG64(seed*1000+p), p=1..4, stable length sort within 64",
                seeds=result)
