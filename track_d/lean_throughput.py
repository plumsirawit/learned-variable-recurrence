"""CPU-only replay throughput. Never update experimental verification caches."""
from concurrent.futures import wait, FIRST_COMPLETED
from collections import Counter
import json
import os
import resource
import statistics
import sys
import time
from .capacity_panel import roots
from .capacity_report import phase
from .cleanup import POST, allowed
from .control import ROOT, atomic, blocked, start
from .data import sha
from .dev import _compile
from .transition import mentions
from .lean_workers import LeanPool, available, profile

OUT=ROOT/'lean-throughput'


def jobs():
    rows=roots()
    by_kind={}
    for tag in ['recipe-large','controls']:
        _,records=phase(tag)
        for (r,prefix),rec in zip(rows,records,strict=True):
            for a in rec['checks']:
                if not a['permitted'] or mentions(r['decl'],a['tac']) or not allowed(a['tac'],r['decl']):
                    continue
                for k in ('direct','post'):
                    if k not in a:
                        continue
                    expected=a[k]['first']['why']
                    code=a['tac']+(POST if k=='post' else '')
                    group=k+'-'+expected
                    key=sha(json.dumps([prefix,r['decl'],code]).encode())
                    by_kind.setdefault(group,{})[key]=(prefix,r['decl'],code,expected)
    tasks={}
    for kind,n in [('direct-lean_error',96),('post-lean_error',32),('direct-verified',16),('post-verified',16)]:
        pool=by_kind[kind]
        tasks.update((k,pool[k]) for k in sorted(pool)[:n])
    if len(tasks)!=160:
        raise ValueError('incorrect replay count')
    return dict(sorted(tasks.items()))


def evaluate(item):
    if blocked():
        raise SystemExit('paused')
    prefix,name,code,expected=item
    rec=_compile(prefix,name,code,address_gib=32)
    return dict(status=rec['why'],expected=expected,s=rec['seconds'])


def bench(tasks,n):
    start_mem=low=available()
    if start_mem<60:
        raise SystemExit('insufficient free memory')
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    t=time.monotonic()
    queue=iter(tasks)
    results={}
    running={}
    settings=profile()
    if settings and settings[0]!=n:
        raise ValueError('worker count must match active profile')
    with LeanPool(max_workers=n) as pool:
        while running or len(results)<len(tasks):
            low=min(available(),low)
            if blocked() or low<40:
                raise SystemExit('paused or memory pressure')
            while len(running)<n:
                k=next(queue,None)
                if k is None:
                    break
                running[pool.submit(evaluate,tasks[k])]=k
            ready,_=wait(running,timeout=.25,return_when=FIRST_COMPLETED)
            for future in ready:
                results[running.pop(future)]=future.result()
    elapsed=time.monotonic()-t
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime
    bad={k:v for k,v in results.items() if v['status']!=v['expected']}
    times=sorted(v['s'] for v in results.values())
    stats=dict(workers=n,inputs=sha(json.dumps(list(tasks)).encode()),cores=sorted(settings[1] if settings else os.sched_getaffinity(0)),
               shared=bool(settings),
               wall_s=elapsed,cpu_s=cpu,rate=len(tasks)/elapsed,
               p50_s=statistics.median(times),p95_s=times[151],max_s=max(times),
               counts=Counter(v['status'] for v in results.values()),mismatch=len(bad),
               initial_gib=start_mem,low_gib=low,max_child_rss_mib=after.ru_maxrss/1024)
    print(n,round(stats['rate'],3),round(stats['p95_s'],2),round(low,1),len(bad),flush=True)
    return dict(stats=stats,results=results)


def main(labels):
    start()
    OUT.mkdir(exist_ok=True)
    tasks=jobs()
    for label in labels:
        n=int(label.split('-')[0])
        if not 1<=n<=96 or not label.replace('-','').isalnum():
            raise ValueError('invalid worker count')
        path=OUT/(label+'.json')
        if path.exists():
            raise ValueError('keep prior measurements')
        result=bench(tasks,n)
        atomic(path,json.dumps(result))
        if result['stats']['mismatch'] or result['stats']['max_s']>30:
            raise SystemExit('unstable replay')


if __name__=='__main__':
    main(sys.argv[1:])
