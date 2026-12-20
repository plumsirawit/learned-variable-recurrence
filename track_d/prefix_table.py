"""E34 portable depth and cost curves plus paired first-slot differences."""
import csv
import sys
from .control import start,blocked
from .chars import read as alphabet
from .local_retrieval import OUT as CACHE,panel,read
from .prefix_rank import PANELS,OUT,prepare
from .prefix_report import interval


def winners(order,slate):
    return {i for i,r in enumerate(order) if r and slate[i][r[0]]}


def table(controls,output):
    tab=csv.writer(output,delimiter='\t',lineterminator='\n')
    tab.writerow('panel policy criterion depth total extra calls early_calls early_s scoring_cpu_s scoring_wall_s first_delta first_low_pp first_high_pp'.split())
    for key in PANELS:
        sites={i:r for i,(r,p) in enumerate(panel(key))}
        info,_=prepare(key)
        alpha=alphabet()
        lens=[[len(alpha.encode(t))+1 if t else 0 for t in row['acts']] for row in info]
        saved=read(CACHE/key/'recent.json')['slots']
        slate=[]
        for i in sites:
            slate.append([s and read(CACHE/key/'checks'/(s+'.json'))['first']['why']=='verified'
                          for s in saved[str(i)]])
        def ordered(scores):
            return winners([sorted((j for j,n in enumerate(row) if n),key=lambda j:scores[i][j])
                            for i,row in enumerate(lens)],slate)
        recent=winners([list(range(8)) for row in lens],slate)
        short=ordered(lens)
        def rows(tag,criterion,curve,cost=None,left=None,right=None):
            contrast=['-']*3
            if left is not None:
                if len(left)!=curve[0]['total']:
                    raise ValueError('first-slot mismatch')
                contrast=[len(left)-len(right),*[round(f,3) for f in interval(sites,left,right)]]
            for k,r in zip((1,2,4,8),curve,strict=True):
                seconds=round(r['seconds'],3) if 'seconds' in r else '-'
                tab.writerow([key,tag,criterion,k,round(r['total'],4),round(r['extra'],4),r.get('calls','-'),
                              r.get('early','-'),seconds,*([round(cost[x],3) for x in ('cpu_s','wall_s')] if cost else ['-','-']),
                              *(contrast if k==1 else ['-']*3)])
        truth=read(OUT/(key+'-report.json'))
        for policy in ('random','recent','shortest'):
            rows(policy,'reference',truth[policy])
        for tag,v in truth['arms'].items():
            if blocked():
                raise SystemExit('stopped')
            def first(name):
                z=read(OUT/(name+'.json'))['values']
                return ordered([[x/n if n else None for n,x in zip(a,b,strict=True)] for a,b in zip(lens,z,strict=True)])
            actual=first(tag)
            rows(tag,'mean_vs_recent',v['mean'],v,actual,recent)
            rows(tag,'mean_vs_shortest',v['mean'],v,actual,short)
            rows(tag,'sum',v['total'],v)
            if controls:
                for c in ('empty','shift'):
                    item=read(OUT/(c+'-'+key+'-report.json'))['arms'][c+'-'+tag]
                    other=first(c+'-'+tag)
                    if len(other)!=item['mean'][0]['total']:
                        raise ValueError('changed first control')
                    rows(tag,c+'_vs_true',item['mean'],item,other,actual)


if __name__=='__main__':
    start()
    table(sys.argv[1:]==['controls'],sys.stdout)
