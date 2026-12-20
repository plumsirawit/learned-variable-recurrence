"""E30. Checkpoint-paired changes at fixed slots and at matched unique calls."""
import csv
import json
import sys
from .control import ROOT,start
from .curriculum_draws import plans
from .paired_reports import compare
from .restart_report import load,policy,score,matched,winners
from .restarts import OUT,support,read


def contrasts():
    for mode in ('repeat','narrow','broad','fixed','expanded'):
        yield 'large-'+mode,'pilot-'+mode
    for size in ('pilot','large'):
        for mode,ref in (('repeat','C'),('narrow','repeat'),('broad','narrow'),
                         ('fixed','broad'),('expanded','fixed'),('expanded','broad'),
                         ('expanded','repeat')):
            yield size+'-'+mode,size+'-'+ref
        yield 'pilot-long',size+'-broad'


def report(seed,j):
    trials=plans(seed,j)
    if read(OUT/f'curricula-{seed}-{j}.done')!=[list(t) for t in trials]:
        raise ValueError('incomplete')
    tasks,base=support()
    sites={b:{i:r for k,(i,r,p,o) in tasks.items() if k.startswith(b)} for b in 'rs'}
    symbolic,_=load('names',tasks)
    ctrl=base.union(*(winners(policy(symbolic,sites[b],b)) for b in 'rs'))
    if len(ctrl)!=77:
        raise ValueError('controls')
    out=dict(arms={},pairs={},seed=seed,stream=j)
    policies={}
    keys=[size+'-C' for size in ('pilot','large')]+[tag.rsplit('-',2)[0] for tag,_,_ in trials]
    for key in keys:
        tag=f'{key}-{seed}-{j}'
        slots,stats=load(tag,tasks)
        p={b:policy(slots,sites[b],b) for b in 'rs'}
        policies[key]=p
        out['arms'][key]=dict(generation=stats,**{b:score(p[b],ctrl) for b in 'rs'})
    for left,right in contrasts():
        delta={}
        for b in 'rs':
            a,c=policies[left][b],policies[right][b]
            delta[b]=dict(slots=compare(sites[b],winners(a),winners(c)),
                          calls=matched(a,c,sites[b],ctrl))
        out['pairs'][left+' vs '+right]=delta
    return out


def table():
    tab=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    tab.writerow('seed stream branch policy reference solve1 solve2 solve4 solve8 extra8 calls repeats early_calls gen_s steps_s slot_delta matched_calls matched_delta matched_new_delta low_pp high_pp'.split())
    for seed in (29,41):
        for j in (0,1):
            rec=read(ROOT/f'curricula-{seed}-{j}.json')
            for name,item in rec['pairs'].items():
                arm,ref=name.split(' vs ')
                for b in 'rs':
                    r=rec['arms'][arm][b]
                    q=item[b]
                    t=q['calls']
                    tab.writerow([seed,j,b,arm,ref,*r['prefix'],r['extra'],r['calls'],r['replays'],r['early_calls'],
                                  round(rec['arms'][arm]['generation']['gen_s'],3),
                                  round(r['seconds']+r['replay_seconds'],3),q['slots']['delta'],t['calls'],
                                  t['x']-t['y'],t['x_new']-t['y_new'],
                                  *[round(v,3) for v in t['effect']['interval_pp']]])


if __name__=='__main__':
    start()
    if sys.argv[1:] == ['table']:
        table()
    else:
        print(json.dumps(report(int(sys.argv[1]),int(sys.argv[2])),indent=2))
