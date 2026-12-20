"""E29b. Difference in the paired width gap on the same development files."""
from collections import defaultdict
import json
import random

from .action_support import controls
from .capacity_report import read,phase
from .control import start,atomic,ROOT,blocked
from .joint_eval import support as primary
from .joint_fit import name as joint_name
from .kernel_fit import name as kernel_name
from .progress_report import support
from .prospective import choose
from .transition import CACHE,mentions


def interaction(rows,wide,small,wide_base,small_base):
    grouped=defaultdict(list)
    for i,(row,p) in enumerate(rows):
        grouped[row['file']].append(int(i in wide)-int(i in small)-int(i in wide_base)+int(i in small_base))
    files=[(sum(v),len(v)) for v in grouped.values()]
    def total(d):
        return sum(z[0] for z in d)
    rng=random.Random(20261219)
    def sample():
        d=rng.choices(files,k=len(files))
        return 100*total(d)/sum(z[1] for z in d)
    x=sorted(sample() for _ in range(3000))
    return dict(delta=total(files),interval_pp=[x[74],x[2924]])


def report(panel):
    rows=primary() if panel=='main' else choose(quiet=True)
    base=controls(panel)
    out={}
    for seed in (29,41):
        if panel=='main':
            ref=read(ROOT/'kernel-summary.json')[str(seed)]['arms']
        else:
            ref=read(ROOT/'prospective-kernel.json')['students'][f'kernel-{seed}']['arms'].copy()
            ref.update(read(ROOT/'prospective-joint.json')['students'][f'joint-{seed}']['arms'])
        policy={}
        for mode in ('broad','fixed','expanded'):
            family='joint' if mode=='broad' else 'kernel'
            for size in ('pilot','large'):
                if blocked():
                    raise SystemExit('paused')
                key=size+'-'+mode
                if panel=='main':
                    tag=f'{family}-{size}-{seed}'
                    name=(joint_name if mode=='broad' else kernel_name)(size,seed,mode)
                else:
                    tag=f'prospective-{family}-{seed}'
                    name=key
                _,records=phase(tag)
                _,e=support(records,name,read(CACHE/(tag+'.json')))
                strict={i for i in e['combined'] if not mentions(rows[i][0]['decl'],
                        records[i]['checks'][records[i]['slots'][name]]['tac'])}
                metrics=dict(applicable=e['applicable'],strict=strict,extra=strict-base)
                r=ref[key]
                if panel=='main':
                    expected=(r['audit']['applicable'],r['strict'],r['strict_new'])
                else:
                    expected=tuple(r['counts'][k] for k in ('applicable','combined','new'))
                if tuple(map(len,metrics.values()))!=expected:
                    raise ValueError('changed event set')
                policy[size,mode]=metrics
        result={}
        for a,b in [('fixed','broad'),('expanded','fixed'),('expanded','broad')]:
            result[a+' vs '+b]={k:interaction(rows,*(policy[s,m][k] for m in (a,b) for s in ('large','pilot')))
                                for k in ('applicable','strict','extra')}
        out[seed]=result
    return out


if __name__=='__main__':
    start()
    result={p:report(p) for p in ('main','additional')}
    atomic(ROOT/'kernel-interaction.json',json.dumps(result,indent=2))
