"""Replay only E2 compiler successes missing an axiom certificate. Preserve initial records."""
import json
import resource
import time
from .control import ROOT, start, blocked, atomic
from .yield_screen import examples, PARENT
from .data import sha
from .dev import certify


def main():
    start()
    folder = ROOT/'yield-screen'
    begin = time.monotonic()
    rows = examples()
    key = sha(json.dumps(rows).encode()+(ROOT/PARENT/'last.pt').read_bytes())
    fixed = set()
    student = set()
    reruns = {}
    for i,(row,prefix) in enumerate(rows):
        rec = json.loads((folder/f'{i}.json').read_text())
        if rec['row']!=row or rec['key']!=key:
            raise ValueError('unaligned')
        for j,a in enumerate(rec['attempts']):
            if a['why']=='uncertified':
                if blocked():
                    return
                a = certify(prefix,row['decl'],a['tactic'])
                reruns[f'{i}-{j}'] = a
            if a['why']=='verified':
                (fixed if j else student).add(i)
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    stats = dict(key=key,student=len(student),fixed=len(fixed),exclusive=len(student-fixed),
                 n=len(reruns),recovered=sum(a['why']=='verified' for a in reruns.values()),
                 cpu_s=time.process_time()+child.ru_utime+child.ru_stime,wall_s=time.monotonic()-begin)
    print(stats)
    atomic(folder/'reconciled.json',json.dumps(dict(stats,reruns=reruns)))


if __name__=='__main__':
    main()
