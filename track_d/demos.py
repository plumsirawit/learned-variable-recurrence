"""D1-E3 training only. A second Lean check is mandatory for each selected demonstration."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import resource
import time

import torch
from .control import ROOT, atomic, start, blocked
from .data import sha
from .dev import BASE, certify
from .yield_screen import PARENT, N, examples

PATH = ROOT/'demos.json'


def collect():
    start()
    t0 = time.monotonic()
    src = ROOT/'yield-screen'
    summary = json.loads((src/'summary.json').read_text())
    if summary['fixed'] < 64:
        raise ValueError('insufficient demonstrations')
    rows = examples()
    key = sha(json.dumps(rows).encode()+(ROOT/PARENT/'last.pt').read_bytes())
    correction = json.loads((src/'reconciled.json').read_text())
    if correction['key']!=key:
        raise ValueError('unaligned corrections')
    jobs = []
    for i,(row,prefix) in enumerate(rows):
        record = json.loads((src/f'{i}.json').read_text())
        if record['key']!=key or record['row']!=row:
            raise ValueError('screen drift')
        for j,(tac, attempt) in enumerate(zip(BASE,record['attempts'][1:],strict=True),1):
            if tac!=attempt['tactic']:
                raise ValueError('wrong label')
            if correction['reruns'].get(f'{i}-{j}',attempt)['why']=='verified':
                jobs.append((i,tac))

    def recheck(job):
        if blocked():
            raise SystemExit('stopped')
        i,tac = job
        row,prefix = rows[i]
        result = certify(prefix,row['decl'],tac)
        return dict(result,index=i,action=tac)

    with ThreadPoolExecutor(max_workers=4) as pool:
        replay = list(pool.map(recheck,jobs))
    pool = {}
    for r in replay:
        if r['why']=='verified':
            g = rows[r['index']][0]['goal']
            pool.setdefault(g,[]).append(r['action'])
    cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    stats = dict(version=1,key=key,screen=N,rechecks=len(jobs),roots=len(pool),
                 actions=Counter(t for ts in pool.values() for t in ts),wall_s=time.monotonic()-t0,
                 cpu_s=time.process_time()+cpu.ru_utime+cpu.ru_stime,
                 verify_s=sum(r['seconds'] for r in replay))
    atomic(ROOT/'recheck.json',json.dumps(dict(stats,replay=replay)))
    print(stats)
    if len(pool)<64:
        raise ValueError('too few verified roots after recheck')
    atomic(PATH,json.dumps(dict(stats,pool=list(pool.items()))))


def build(arm, seed, raw, encode):
    info = json.loads(PATH.read_text())
    pool = info['pool']
    if arm not in ('H','M','S') or len(pool)<64:
        raise ValueError('not an E3 arm or missing data')
    human = {t:[] for t in BASE}
    for g,t in raw:
        if t in human:
            human[t].append(g)
    rng = torch.Generator().manual_seed(seed+20261220)
    selected = []
    labels = []
    for _ in range(4000):
        def choose(xs):
            return xs[int(torch.randint(len(xs),(1,),generator=rng))]
        g, options = choose(pool)
        t = choose(options)
        human_goal = choose(human[t])  # consume identical RNG draws in every arm
        selected.append((human_goal if arm=='M' else g,t))
        labels.append(t)
    additions = encode(selected,192)
    if len(additions)!=4000:
        raise ValueError('lost label')
    spec = dict(arm=arm, parent=sha((ROOT/PARENT/'last.pt').read_bytes()), demos=sha(PATH.read_bytes()),
                replacements=0 if arm=='H' else len(selected), action_counts={} if arm=='H' else dict(Counter(labels)),
                unique_replacements=0 if arm=='H' else len({g for g,t in selected}))
    return additions,spec


if __name__ == '__main__':
    collect()
