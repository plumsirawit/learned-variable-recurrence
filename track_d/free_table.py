"""Export aggregate verification counts only for E41, E46, E49 and E58."""
import csv
import sys
from .control import start
from .repeat_check import SITES,OUT as REP
from .context_draws import FROZEN,OUT as CTX,PANELS
from .restarts import read


def reports(mode):
    if mode=='repeat':
        for seed in (29,41):
            d=read(REP/f'{seed}.json')
            if d['sites']!=SITES or set(d['suffix'])!={'verified'}:
                raise ValueError('invalid report')
            for j in (0,1):
                arms={k[:-2]:v for k,v in d['arms'].items() if k.endswith('-'+str(j))}
                pairs={k.split(' stream')[0]:v for k,v in d['pairs'].items() if k.endswith('stream'+str(j))}
                yield 'additional',seed,j,arms,pairs
    elif mode in ('labels','types'):
        if mode=='types':
            from .type_draw import OUT,SIGNATURE
        else:
            from .label_check import OUT,SIGNATURE
        for label in PANELS:
            for seed in (29,41):
                name=f'report-{seed}-0.json' if mode=='types' else f'combined-{seed}.json'
                d=read(OUT/label/name)
                if (d['inputs']!=SIGNATURE or seed!=d['seed'] or
                    (mode=='types' and (set(d['suffix'])!={'verified'} or d['j']!=0))):
                    raise ValueError('invalid report')
                yield label,seed,0,d['arms'],d['pairs']
    elif mode=='context':
        for label in PANELS:
            for seed in (29,41):
                for j in (0,1):
                    d=read(CTX/label/f'report-{seed}-{j}.json')
                    if d['inputs']!=FROZEN or set(d['suffix'])!={'verified'} or (seed,j)!=(d['seed'],d['j']):
                        raise ValueError('invalid report')
                    yield label,seed,j,d['arms'],d['pairs']
    else:
        raise ValueError('unknown table')


def export(mode,table):
    writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    headers=['panel','seed','stream']
    if table=='arms':
        writer.writerow(headers+['arm','k1','k2','k4','k8','extra','beyond','checks','replays','check_s',
            'replay_s','early_checks','early_s','tokens','gen_s','peak_bytes','cap2','cap4'])
    elif table=='pairs':
        writer.writerow(headers+['arm','baseline','delta8','lo8_pp','hi8_pp','checks','a','b','extra_a','extra_b',
            'delta','gained','lost','low_pp','high_pp','exact_p','delta_cap2','delta_cap4'])
    else:
        raise ValueError('unknown table')
    for label,seed,j,arms,pairs in reports(mode):
        if (len(arms),len(pairs))!=((6,6) if mode=='labels' else (4,4)):
            raise ValueError('incomplete grid')
        if table=='arms':
            for arm,v in arms.items():
                g=v['generation']
                writer.writerow([label,seed,j,arm,*v['prefix'],v['extra'],v.get('beyond',v.get('extra_portfolio')),
                    v['calls'],v['replays'],round(v['seconds'],3),round(v['replay_seconds'],3),v['early_calls'],
                    round(v['early_seconds'],3),g['tokens'],round(g['gen_s'],3),g['peak'],
                    *[v['caps'][k]['prefix'][-1] if 'caps' in v else '-' for k in ('2','4')]])
        else:
            for pair,v in pairs.items():
                a,b=pair.split(' vs ')
                c=v['calls']
                effect=c['effect']
                delta=v['slots']['delta']
                if delta!=arms[a]['prefix'][-1]-arms[b]['prefix'][-1] or effect['delta']!=c['x']-c['y']:
                    raise ValueError('paired comparison mismatch')
                writer.writerow([label,seed,j,a,b,delta,*[round(n,3) for n in v['slots']['interval_pp']],
                    c['calls'],c['x'],c['y'],c['x_new'],c['y_new'],effect['delta'],effect['gained'],effect['lost'],
                    *[round(n,3) for n in effect['interval_pp']],round(effect['exact_p'],5),
                    *[v['caps'][k]['delta'] if 'caps' in v else '-' for k in ('2','4')]])


if __name__=='__main__':
    start()
    export(*sys.argv[1:])
