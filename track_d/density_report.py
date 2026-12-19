"""Final single-size E19 readout with paired bootstrap by source file."""
import json
import sys
from .capacity_panel import FIXED, PANEL, roots
from .capacity_report import phase, extract, read, summarize, general
from .control import ROOT, start
from .density_data import ARMS, OUT, SEEDS, run_name
from .progress_report import support
from .recipe_data import OUT as BASE
from .recipe_report import trajectory
from .replication_report import interval
from .transition import CACHE, mentions


def report(seed):
    if seed not in SEEDS:
        raise ValueError('invalid seed')
    sites = dict(enumerate(read(PANEL/'sites.json')))
    decls = [r['decl'] for r,p in roots()]
    _,controls = phase('controls')
    fixed = set.union(*(summarize(extract(controls,k))[1]['combined'] for k in FIXED))
    expanded = fixed|set(read(PANEL/'finisher/summary.json')['solved'])
    result = dict(seed=seed,controls=len(fixed),expanded=len(expanded),arms={},pairs={})
    if len(sites)!=512:
        raise ValueError('panel drift')
    meta = read(OUT/f'{seed}.json')
    events = {}
    for tag in [f'density-{seed}']+(['recipe-pilot'] if seed==17 else []):
        _,records = phase(tag)
        audits = read(CACHE/(tag+'.json'))
        whole = read(BASE/tag/'whole.json')
        if len(whole)!=512:
            raise ValueError('incomplete scripts')
        for a in ARMS:
            run = run_name(seed,a)
            if run.rsplit('-',1)[0]!=tag:
                continue
            info = read(ROOT/run/'summary.json')
            expected = meta['source'] if tag=='recipe-pilot' else meta['sha256']
            if (info['params']!=11331200 or info['seed']!=seed or info['data_sha256']!=expected
                    or info['objective']!=a or info['targets']!=sum(d['targets'] for d in meta['draws'][a])):
                raise ValueError('incompatible training')
            counts,e = support(records,run,audits)
            raw,_ = summarize(extract(records,run))
            e['novel'] = e['combined']-expanded
            actions = extract(records,run)
            e['strict'] = {i for i in e['combined'] if not mentions(decls[i],actions[i]['tac'])}
            e['whole'] = {i for i,w in enumerate(whole) if w.get(run) in ('single','multi')}
            events[a] = e
            result['arms'][a] = dict(metrics=general(run),raw=raw,audit=counts,
                                    strict=len(e['strict']),strict_new=len(e['strict']-expanded),
                                    beyond=len(e['novel']),whole=len(e['whole']),train=trajectory(run))
    for a,b in ('CT','GT','ST','CS','CR','CH','HG'):
        diffs = {}
        for metric in ('applicable','changed','combined','direct','novel','whole','strict'):
            x,y = events[a][metric],events[b][metric]
            diffs[metric] = dict(delta=len(x)-len(y),gained=len(x-y),lost=len(y-x),
                                 interval_pp=interval(sites,x,y))
        result['pairs'][a+' vs '+b] = diffs
    return result


if __name__=='__main__':
    start()
    print(json.dumps(report(int(sys.argv[1])),indent=2))
