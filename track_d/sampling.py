"""E14d. Reuse the E9 decoder, slate checks and controls under a capped ticket."""
import json
import sys
from .capacity import name,check_run,remaining
from .capacity_metrics import names
from .control import ROOT,start,blocked
from .data import sha
from .decode import main as decode
from .names import simp
from .slate import OUT,run,support


def plans():
    for tag in ('primary','paired'):
        for arm,seed,rate in names(tag):
            check_run(arm,seed,rate)
            checkpoint=name(arm,seed,rate)
            for sample,base in enumerate((20261220,20261231)):
                label=f'draw-{arm}-{seed}-{sample}'
                if arm=='reference' and seed==17 and sample==0:
                    label='wide-T'
                yield label,checkpoint,base


def inputs(arm,rows,ids):
    if arm=='name8':
        return {i:[a for a,n in simp(rows[i][0],i)] for i in ids}
    _,run_id,base=next(p for p in plans() if p[0]==arm)
    checkpoint=sha((ROOT/run_id/'last.pt').read_bytes())
    result={}
    for off in range(0,len(ids),8):
        group=ids[off:off+8]
        goals=[rows[i][0]['goal'] for i in group]
        key=sha(json.dumps([arm,checkpoint,goals,base+off]).encode())
        data=json.loads((OUT/arm/f'batch-{off}.json').read_text())
        if (data['key']!=key or data['arm']!=arm or data['ids']!=group or data['run']!=run_id or
            data['checkpoint']!=checkpoint or data['seed']!=base+off):
            raise ValueError('stale sample')
        for i,b in zip(group,data['outputs'],strict=True):
            if b['goal_sha256']!=sha(rows[i][0]['goal'].encode()):
                raise ValueError('changed goal')
            result[i]=[s['text'] for s in b['steps']]
    return result


def study(control):
    rows,ids=support()
    if control:
        run('name8',rows,ids,inputs)
        return
    for arm,checkpoint,base in plans():
        if blocked():
            raise SystemExit('stopped')
        if arm=='wide-T':
            matched=inputs(arm,rows,ids)
            old=json.loads((OUT/arm/'slots.json').read_text())['actions']
            if any(matched[i]!=old[str(i)] for i in ids):
                raise ValueError('incorrect archived slate')
        else:
            run(arm,rows,ids,inputs)


if __name__=='__main__':
    start()
    mode=sys.argv[1]
    if mode=='capacity-draws':
        budget=min(900,int(remaining()))
        if budget<850:
            raise SystemExit('insufficient time')
        decode([p for p in plans() if p[0]!='wide-T'],budget)
    elif mode in ('name8','verify'):
        study(mode=='name8')
    elif mode=='preflight':
        rows,ids=support()
        print(list(plans()))
        for arm in ('wide-T','name8'):
            slates=inputs(arm,rows,ids)
            if len(slates)!=453 or any(len(z)!=8 for z in slates.values()):
                raise ValueError('missing proposal')
    else:
        raise ValueError(mode)
