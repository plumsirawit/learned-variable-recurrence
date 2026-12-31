"""Aggregate stage and final measurements, paired by theorem and bootstrapped by file."""
import json
from .capacity_panel import FIXED, PANEL
from .capacity_report import phase, extract, read, summarize, general
from .control import ROOT, start
from .progress_report import support
from .recipe_data import OUT, ARMS, PHASE, STEPS
from .replication_report import interval
from .transition import CACHE


def trajectory(run,schedule=(PHASE,STEPS)):
    boundary,steps=schedule
    meta=read(ROOT/run/'summary.json')
    if meta['step']!=steps or meta['phase']!=boundary or meta['contended']:
        raise ValueError('unfinished')
    stages=[]
    for low,high in [(0,boundary),(boundary,steps)]:
        recs=[x for x in meta['records'] if low<x['step']<=high]
        if sum(r['updates'] for r in recs)!=high-low:
            raise ValueError('missing updates')
        probes=[x for x in meta['probes'] if low<x['step']<=high]
        if probes[0]['step']!=low+1 or probes[-1]['step']!=high:
            raise ValueError('incomplete statistics')
        stages.append(dict(clipped=sum(r['clipped'] for r in recs)/(high-low),
                           grad=sum(r['updates']*r['grad_mean'] for r in recs)/(high-low),
                           maximum=max(r['grad_max'] for r in recs),
                           targets=sum(r['targets'] for r in recs),
                           train=recs[-1]['train'],cal=recs[-1]['cal'],
                           cal_min=min(r['cal'] for r in recs),first=probes[0],last=probes[-1]))
    return dict(initial=meta['initial'],stages=stages,records=meta['records'],
                speed=meta['positions']/meta['wall_s'],params=meta['params'],
                peak=meta['peak_bytes'],nonpad=meta['nonpad'],wall_s=meta['wall_s'],
                save_s=meta['save_s'],cpu_s=meta['cpu_s'],positions=meta['positions'])


def report(early=False):
    sites=dict(enumerate(read(PANEL/'sites.json')))
    _,records=phase('controls')
    expanded=set(read(PANEL/'finisher/summary.json')['solved'])
    ctrl=set.union(*(summarize(extract(records,k))[1]['combined'] for k in FIXED))
    expanded.update(ctrl)
    result=dict(controls=len(ctrl),expanded=len(expanded),arms={},pairs={})
    events={}
    for size in ('pilot','large'):
        suffix='-stage1' if early else ''
        tag='recipe-'+size+suffix
        _,records=phase(tag)
        audits=read(CACHE/(tag+'.json'))
        whole=read(OUT/tag/'whole.json')
        if len(whole)!=len(sites) or len(records)!=len(sites):
            raise ValueError('incomplete')
        for a in ARMS:
            key=size+'-'+a
            run='recipe-'+key+suffix
            counts,e=support(records,run,audits)
            actions=extract(records,run)
            raw,_=summarize(actions)
            if any(a['direct']['verified'] and not a['permitted'] for a in actions if 'direct' in a):
                raise ValueError('unsupported win')
            complete={i for i,r in enumerate(whole) if r.get(run) in ('single','multi')}
            e['whole']=complete
            e['novel']=e['combined']-expanded
            events[key]=e
            result['arms'][key]=dict(raw=raw,audit=counts,metrics=general(run),
                                     whole_count=len(complete),whole_new=len(complete-expanded),
                                     multiline=sum(r.get(run)=='multi' for r in whole),
                                     line_candidates=sum(r.get(run) in ('failed','unsupported','multi') for r in whole),
                                     extra=len(e['combined']-ctrl),beyond=len(e['novel']),
                                     train=trajectory('recipe-'+key))
    pairs=[(size+'-'+a,size+'-T') for size in ('pilot','large') for a in 'BC']
    pairs.extend(('large-'+a,'pilot-'+a) for a in ARMS)
    for x,y in pairs:
        diffs={}
        for metric in ('combined','applicable','changed','direct','whole','novel'):
            a,b=events[x][metric],events[y][metric]
            diffs[metric]=dict(delta=len(a)-len(b),gained=len(a-b),lost=len(b-a),
                               interval_pp=interval(sites,a,b))
        result['pairs'][x+' vs '+y]=diffs
    return result


if __name__=='__main__':
    import sys
    start()
    print(json.dumps(report(sys.argv[1:]==['early']),indent=2))
