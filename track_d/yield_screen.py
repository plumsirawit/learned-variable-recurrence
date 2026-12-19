"""D1-E2. Estimate the supply of short verified training demonstrations."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import heapq
import json
import resource
import time

from .control import ROOT, SHARED, start, blocked, atomic
from .data import eligible, sha, MATHLIB, REV
from .dev import BASE, source_prefix, predict, certify

N = 1024
PARENT = 'formal-192-17'


def examples():
    manifest = json.loads((ROOT/'trace_manifest.json').read_text())
    if manifest['revision'] != REV or manifest['pairs_sha256'] != sha((ROOT/'pairs.json').read_bytes()):
        raise ValueError('trace mismatch')
    allowed = set(eligible())
    clean = {tuple(row) for row in json.loads((ROOT/'pairs.json').read_text())}
    seen = set()
    items = []
    for rel, expected in manifest['inputs']:
        if rel not in allowed or blocked():
            raise ValueError('stopped or invalid file')
        raw = (SHARED/'traces'/(rel.replace('/','__')+'.json.gz')).read_bytes()
        if sha(raw)!=expected:
            raise ValueError('trace changed')
        trace = json.loads(gzip.decompress(raw))
        lines = (MATHLIB/rel).read_text().splitlines(keepends=True)
        for t in trace['tactics']:
            g,a = t['goals'],t['tactic'].strip()
            if not t['first'] or (g,a) not in clean or g in seen:
                continue
            line = t['decl_line']
            if not line or t['decl_kind'] not in ('lemma','theorem'):
                continue
            prefix = source_prefix(lines,line-1,t['decl'])
            if not prefix:
                continue
            seen.add(g)
            rank = sha(f"D1-E2/{rel}/{line}".encode())
            row = dict(goal=g,decl=t['decl'],file=rel,decl_line=line,tactic=a,rank=rank)
            items.append((rank,row))
    result = []
    for _,row in heapq.nsmallest(N,items,key=lambda x:x[0]):
        lines = (MATHLIB/row['file']).read_text().splitlines(keepends=True)
        result.append((row,source_prefix(lines,row['decl_line']-1,row['decl'])))
    if len(result)!=N:
        raise ValueError(len(result))
    return result


def main():
    start()
    begin = time.monotonic()
    out = ROOT/'yield-screen'
    out.mkdir(exist_ok=True)
    rows = examples()
    key = sha(json.dumps(rows).encode()+ (ROOT/PARENT/'last.pt').read_bytes())
    preds = []
    for i in range(0,N,32):
        if blocked():
            return
        path = out/f'gen-{i}.json'
        if not path.exists():
            t = time.monotonic()
            batch = predict(rows[i:i+32],PARENT)
            atomic(path,json.dumps(dict(key=key,rows=batch,seconds=time.monotonic()-t)))
        rec = json.loads(path.read_text())
        if rec['key']!=key:
            raise ValueError('stale predictions')
        preds += rec['rows']
    print('generated',len(preds),time.monotonic()-begin,key)

    def work(i):
        path = out/f'{i}.json'
        row,prefix = rows[i]
        if not path.exists():
            attempts = []
            for tac in (preds[i]['tactic'],*BASE):
                if blocked():
                    return
                attempts.append(dict(tactic=tac,**certify(prefix,row['decl'],tac)))
            atomic(path,json.dumps(dict(key=key,row=row,attempts=attempts)))
        rec = json.loads(path.read_text())
        if rec['key']!=key:
            raise ValueError('stale attempt')
        return rec['attempts']

    with ThreadPoolExecutor(max_workers=5) as pool:
        checks = list(pool.map(work,range(N)))
    if None in checks:
        return
    def successes(actions):
        return {i for i,slate in enumerate(checks) if any(slate[j]['why']=='verified' for j in actions)}
    student, fixed = successes([0]), successes(range(1,5))
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    summary = dict(n=N,student=len(student),fixed=len(fixed),exclusive=len(student-fixed),
                   per_control={a:len(successes([j+1])) for j,a in enumerate(BASE)},
                   student_actions=Counter(preds[i]['tactic'] for i in student),
                   status=Counter(a['why'] for s in checks for a in s),
                   tokens=sum(x['tokens'] for x in preds),
                   gen_s=sum(json.loads(p.read_text())['seconds'] for p in out.glob('gen-*.json')),
                   student_verify_s=sum(s[0]['seconds'] for s in checks),
                   fixed_verify_s=sum(a['seconds'] for s in checks for a in s[1:]),
                   wall_s=time.monotonic()-begin,cpu_s=time.process_time()+usage.ru_utime+usage.ru_stime)
    print(summary)
    atomic(out/'summary.json',json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
