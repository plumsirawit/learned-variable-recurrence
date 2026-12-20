"""Install the validated local E25 setting without changing verifier semantics."""
import json
import os
from .control import atomic, start
from .lean_workers import RESERVED, SHARED


def install():
    start()
    dest=SHARED/'profile.json'
    if dest.exists():
        raise FileExistsError(dest)
    if os.cpu_count()!=128:
        raise ValueError('different CPU topology')
    cpus=sorted(set(range(64))-RESERVED)
    panel=None
    for label in ('6','12','24','40','54','72-smt','90-smt','54-repeat','40-repeat'):
        stats=json.loads((SHARED/(label+'.json')).read_text())['stats']
        panel=panel or stats['inputs']
        if (panel!=stats['inputs'] or stats['mismatch'] or stats['max_s']>30 or
            stats['low_gib']<60 or stats['counts']!={'lean_error':128,'verified':32}):
            raise ValueError('review measurements before enabling')
    atomic(dest,json.dumps(dict(workers=54,cpus=cpus,panel=panel)))


if __name__=='__main__':
    install()
