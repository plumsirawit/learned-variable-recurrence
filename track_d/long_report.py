"""E53. Pair across width and source diversity before resampling files."""
import json
from .action_support import controls
from .control import start,blocked,atomic
from .joint_eval import support
from .kernel_interaction import interaction
from .long_fit import OUT,PARAMS,SEEDS,ARMS,DIGEST,SCHEDULE,check,name,load
from .paired_reports import compare
from .prospective import choose
from .prospective_report import results
from .transfer_eval import scores


def report(label):
    rows=support() if label=='main' else choose(quiet=True)
    sites={i:r for i,(r,p) in enumerate(rows)}
    base=controls(label)
    out={}
    for seed in SEEDS:
        keys=[s+'-'+m for s in PARAMS for m in ARMS]
        if (OUT/f'additional-{seed}.eval').read_text()!=DIGEST[seed]:
            raise ValueError('unconfirmed')
        if label=='main':
            arms,ev={},{}
            meta=load(OUT/f'{seed}.json')
            for k in keys:
                if blocked():
                    raise SystemExit('paused')
                s,m=k.split('-')
                check(s,seed,m,meta)
                arms[k],ev[k]=scores(f'longfit-{s}-{seed}',name(s,seed,m),base,
                                     [r['decl'] for r,p in rows],SCHEDULE)
        else:
            raw,ev=results(rows,f'exposure-{seed}',keys,base)
            arms=raw['arms']
            for v in ev.values():
                v.update(strict=v['combined'],strict_new=v['new'])
        metrics=['applicable','changed','direct','strict','strict_new']
        pairs=[(s+'-broad',s+'-compact') for s in PARAMS]+[('large-'+m,'pilot-'+m) for m in ARMS]
        effects={x+' vs '+y:{k:compare(sites,ev[x][k],ev[y][k]) for k in metrics} for x,y in pairs}
        cross={k:interaction(rows,*(ev[x][k] for x in ('large-broad','pilot-broad','large-compact','pilot-compact')))
               for k in metrics}
        out[seed]=dict(arms=arms,effects=effects,cross=cross)
    return out


if __name__=='__main__':
    start()
    atomic(OUT/'report.json',json.dumps({k:report(k) for k in ('main','additional')},indent=2))
