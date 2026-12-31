"""Aggregate completed D0-E3 jobs. Require every expected record and cold replay."""
from collections import Counter
import hashlib
import json
import math
import sys

from .control import ROOT, start
from .data import sha
from .fetch import REVS
from .kimina import panel
from .metrics import paired
from .mixed import manifest
from .valid import files, FIXED


def interval(x,n):
    z = 1.95996398454
    p = x/n
    center = (p+z*z/(2*n))/(1+z*z/n)
    radius = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [center-radius,center+radius]


def attempts(paths,model):
    rows = {}
    batches = []
    for i in range(0,len(paths),16):
        b = json.loads((ROOT/f'valid/{model}-{i}.json').read_text())
        if (b['interrupted'] or b['cap']!=4096 or b['seed']!=20261219+i or
                b['revision']!=REVS[model]):
            raise ValueError('invalid batch')
        batches.append(b)
        for p,r in zip(paths[i:i+16],b['rows'],strict=True):
            if (r['name']!=p.stem or r['sha256']!=sha(p.read_bytes()) or r['k']!=1 or
                    r['finish'] not in ('eos','length') or not 1<=r['tokens']<=4096):
                raise ValueError('record mismatch')
            rows[p.stem]=r
    sec = sum(b['gen_s'] for b in batches)
    n = sum(r['tokens'] for r in rows.values())
    return rows,dict(gen_s=sec,tokens=n,tokens_per_s=n/sec,tokens_per_problem=n/len(rows),
                     cpu_s_last_batch=batches[-1]['cpu_s'],
                     peak_bytes=max(b['peak_bytes'] for b in batches),
                     reserved_bytes=max(b['reserved_bytes'] for b in batches))


def collect(models):
    paths = files()
    excluded = {p.stem for p in panel()+manifest()}
    whole = {p.stem for p in paths}
    if len(whole-excluded)!=224:
        raise ValueError('pilot mismatch')
    solved = {}
    details = {}
    generation = {}
    checks = {}
    digest = hashlib.sha256()
    for arm in ('version',*FIXED,*models):
        folder = ROOT/'valid-checks'/(arm if arm in models else 'symbolic')
        checks[folder.name]=json.loads((folder/'summary.json').read_text())
        rows = {}
        if arm in models:
            rows,generation[arm]=attempts(paths,arm)
        solved[arm]=set()
        details[arm]={}
        for p in paths:
            raw=(folder/f'{p.stem}-{arm}.json').read_bytes()
            digest.update(raw)
            record=json.loads(raw)
            row=rows.get(p.stem)
            key=sha(p.read_bytes()+json.dumps([arm,row]).encode())
            if (key!=record['key'] or record['action']!=arm or record['name']!=p.stem):
                raise ValueError('stale result')
            why=record['why']
            if why=='verified':
                if record['initial']['why']!='verified' or (record['again'] or {}).get('why')!='verified':
                    raise ValueError('missing proof replay')
                solved[arm].add(p.stem)
            details[arm][p.stem]=(why,row['finish'] if row else None,record['initial']['seconds'],
                                   record['again']['seconds'] if record['again'] else 0.)
    controls = set.union(*(solved[k] for k in FIXED))
    for model in models:
        n = len(solved[model]-controls)
        generation[model]['gen_s_per_extra'] = generation[model]['gen_s']/n if n else None

    def subset(names):
        result = {}
        for arm,d in details.items():
            events = [d[i] for i in sorted(names)]
            counts = Counter(e[0] for e in events)
            s = dict(attempts=counts,check_s=sum(e[2] for e in events),replay_s=sum(e[3] for e in events))
            if arm in models:
                s.update(finish=Counter(e[1] for e in events),
                         by_finish=Counter(e[1]+'/'+e[0] for e in events),
                         paired_vs_controls=paired(solved[arm]&names,controls&names),
                         wilson95=interval(len(solved[arm]&names),len(names)))
            result[arm]=s
        result['combined']=dict(n=len(names),symbolic=len(controls&names),
                                all_methods=len(set.union(*solved.values())&names))
        if len(models)==2:
            result['combined'].update(RL_vs_Distill=paired(solved['RL']&names,solved['Distill']&names),
                   residual_RL_vs_Distill=paired((solved['RL']&names)-controls,(solved['Distill']&names)-controls))
        return result
    return dict(replay_sha256=digest.hexdigest(),generation=generation,checks=checks,
                all=subset(whole),fresh=subset(whole-excluded))


if __name__=='__main__':
    start()
    models=sys.argv[1:] or list(REVS)
    if len(set(models))!=len(models) or any(m not in REVS for m in models):
        raise ValueError('unknown model')
    print(json.dumps(collect(models),indent=2))
