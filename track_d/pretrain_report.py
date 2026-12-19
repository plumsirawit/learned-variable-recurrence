"""Coupled gradients, calibrated choices and independently checked paired outcomes."""
import json
from .capacity_panel import PANEL, FIXED
from .capacity_report import phase, extract, read, summarize, general
from .control import start
from .pretrain import name, check, selection, OUT
from .pretrain_eval import plans
from .progress_report import support
from .recipe_data import OUT as REC
from .recipe_report import trajectory
from .replication_report import interval
from .transition import CACHE

METRICS = ('combined','novel','changed','applicable','direct','whole')


def effects(sites,events):
    pairs = {}
    for x,y in [('pilot-C','pilot-T'),('large-C','large-T'),
                ('large-C','pilot-C'),('large-T','pilot-T')]:
        diffs = {}
        for k in METRICS:
            a,b = events[x][k],events[y][k]
            diffs[k] = dict(delta=len(a)-len(b),gained=len(a-b),lost=len(b-a),
                            interval_pp=interval(sites,a,b))
        pairs[x+' vs '+y] = diffs
    interaction = {k:pairs['large-C vs large-T'][k]['delta']-
                   pairs['pilot-C vs pilot-T'][k]['delta'] for k in METRICS}
    return dict(pairs=pairs,interaction=interaction)


def report():
    chosen = read(OUT/'selection.json')
    if chosen!=selection():
        raise ValueError('selection drift')
    sites = dict(enumerate(read(PANEL/'sites.json')))
    _,controls = phase('controls')
    fixed = set.union(*(summarize(extract(controls,k))[1]['combined'] for k in FIXED))
    expanded = fixed|set(read(PANEL/'finisher/summary.json')['solved'])
    result = dict(selection=chosen,controls=len(fixed),expanded=len(expanded),seeds={})
    for seed in (17,29,41):
        arms,events = {},{}
        plan = plans(seed,chosen['chosen'])
        for tag in sorted({t for t,spec in plan.values()}):
            _,records = phase(tag)
            audits = read(CACHE/(tag+'.json'))
            whole = read(REC/tag/'whole.json')
            if len(sites)!=512 or len(whole)!=512:
                raise ValueError('incomplete verification')
            for (size,a),(t,spec) in plan.items():
                if tag!=t:
                    continue
                key = size+'-'+a
                run = name(*spec)
                m = check(spec)
                counts,e = support(records,run,audits)
                raw,_ = summarize(extract(records,run))
                e['novel'] = e['combined']-expanded
                e['whole'] = {i for i,w in enumerate(whole) if w.get(run) in ('single','multi')}
                events[key] = e
                arms[key] = dict(run=run,rate=m['lr'],raw=raw,audit=counts,metrics=general(run),
                                 beyond=len(e['novel']),whole=len(e['whole']),train=trajectory(run),
                                 padded_6ND=6*m['params']*m['positions'])
        result['seeds'][seed] = dict(arms=arms,**effects(sites,events))
    return result


if __name__=='__main__':
    start()
    print(json.dumps(report(),indent=2))
