"""Conservative census on pinned training sources. No access past the safe frontier."""
import gzip
import json
import re
import subprocess
import time
from collections import Counter

from .control import ROOT, SHARED, start, blocked, atomic
from .data import REV, MATHLIB, norm, overlap_index, sha, split_of
from .valid import files

OUT = ROOT/'data-v2'
PROBE_HASH = '06c975686aa45683d537ac50ada6618678dc20d49e43bfe5b048fbedc9a7d1f3'


def safe_prefix(ordered, maybe, bound=1540):
    upper = 0
    for path in ordered:
        # No source/trace read after bound. Even the next file might be a reserve.
        if upper>=bound:
            break
        upper += int(maybe(path))
        yield path,upper


def select():
    if sha((ROOT/'repo/track_c/prefix.py').read_bytes())!=PROBE_HASH:
        raise ValueError('site counter drift')
    from track_c.prefix import patch as sites
    raw = subprocess.check_output(['git','-C',MATHLIB,'ls-tree','-r','-z',REV,'Mathlib'])
    obj = {}
    for line in raw.decode().split('\0'):
        if not line:
            continue
        meta,path = line.split('\t')
        if path.endswith('.lean') and split_of(path)=='train':
            if not meta.startswith('100644 blob '):
                raise ValueError('unexpected source type')
            obj[path]=meta.split()[-1]
    ordered = sorted(obj,key=lambda p:sha(('C21'+p).encode()))
    history = []
    with subprocess.Popen(['git','-C',MATHLIB,'cat-file','--batch'],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        def maybe(path):
            if blocked():
                raise SystemExit('interrupted')
            proc.stdin.write((obj[path]+'\n').encode())
            proc.stdin.flush()
            oid,kind,n = proc.stdout.readline().decode().split()
            if oid!=obj[path] or kind!='blob':
                raise ValueError('pinned object mismatch')
            data = proc.stdout.read(int(n))
            if len(data)!=int(n) or proc.stdout.read(1)!=b'\n':
                raise ValueError('short read')
            # Match Path.read_text universal newline behavior.
            text = data.decode().replace('\r\n','\n').replace('\r','\n')
            count = len(sites(text)[1])
            history.append((path,oid,count))
            return 1<=count<=7
        try:
            records=list(safe_prefix(ordered,maybe))
        finally:
            proc.stdin.close()
        if proc.wait()!=0 or records[-1][1]!=1540:
            raise ValueError('unexpected frontier')
    return history


def clean(history):
    devpath = SHARED/'mathlib_ds/dev_theorems.jsonl'
    if sha(devpath.read_bytes())!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('development split drift')
    dev = [json.loads(line) for line in devpath.read_text().splitlines()]
    # Filter direct statement matches as a supplement to the project dev screen.
    mini = [dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in files()]
    overlaps = overlap_index(dev+mini)
    observed = set()
    rows = []
    inputs = []
    tally = Counter()
    for rel,oid,n in history:
        if blocked():
            raise SystemExit('interrupted')
        path = SHARED/'traces'/(rel.replace('/','__')+'.json.gz')
        if not path.is_file():
            tally['missing']+=1
            continue
        buf = path.read_bytes()
        t = json.loads(gzip.decompress(buf))
        if t['file']!=rel or split_of(rel)!='train':
            raise ValueError('identity mismatch')
        if t['errors']:
            tally['file_errors']+=1
            continue
        inputs.append([rel,oid,sha(buf)])
        for r in t['tactics']:
            g,a = r['goals'],r['tactic'].strip()
            k = (norm(g),a)
            tally['raw']+=1
            if not g or not a or re.search(r'\b(sorry|admit|native_decide|axiom|run_tac)\b',a):
                tally['invalid']+=1
            elif k in observed:
                tally['duplicate']+=1
            elif overlaps(g):
                tally['overlap']+=1
            else:
                rows.append((g,a))
                observed.add(k)
    content=json.dumps(rows,ensure_ascii=False)
    lengths=sorted(len(g.encode())+len(a.encode())+2 for g,a in rows)
    stats=dict(version=2,revision=REV,seen=len(history),kept_files=len(inputs),
               possible_sparse=sum(1<=n<=7 for p,h,n in history),counts=tally,
               byte_count=sum(lengths),p50=lengths[len(rows)//2],p95=lengths[int(.95*len(rows))],
               pairs=len(rows),pairs_sha256=sha(content.encode()),
               distinct_goals=len({g for g,a in rows}),distinct_actions=len({a for g,a in rows}),
               dev_sha=sha(devpath.read_bytes()),mini_valid=len(mini),counter_sha256=PROBE_HASH)
    atomic(OUT/'pairs.json',content)
    atomic(OUT/'trace_manifest.json',json.dumps(dict(stats,inputs=inputs)))
    atomic(OUT/'data_summary.json',json.dumps(stats,indent=2))
    print(stats)


if __name__=='__main__':
    start()
    OUT.mkdir(exist_ok=True)
    if (OUT/'data_summary.json').exists():
        raise SystemExit('already built')
    history = select()
    print('source frontier',len(history))
    atomic(OUT/'sources.json',json.dumps(history))
    clean(history)
