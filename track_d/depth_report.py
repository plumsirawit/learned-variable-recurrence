"""D0 E6. Exact token accounting and verified coverage at fixed inference depths."""
import json
import sys
from .control import ROOT, start, blocked
from .cutoffs import uniform, policy, FOUR
from .cutoff_report import solved,arm
from .data import sha
from .metrics import paired
from .valid_report import attempts,interval
from .valid import files

KINDS=('Distill','RL')


def curve(order,panel,auto,wins,costs):
    solved_here=set()
    offered=gated=early=0
    points={}
    for i,slot in enumerate(order,1):
        if not panel.issubset(costs[slot]):
            raise ValueError('missing slot')
        n=sum(costs[slot][p] for p in panel)
        residual=panel-auto
        n_gated=sum(costs[slot][p] for p in residual)
        n_early=sum(costs[slot][p] for p in residual-solved_here)
        added=(wins[slot]&panel)-solved_here
        solved_here.update(added)
        offered+=n
        gated+=n_gated
        early+=n_early
        points[i]=dict(n=len(panel),verified=len(solved_here),wilson=interval(len(solved_here),len(panel)),
                       extra=len(solved_here-auto),union=len((auto&panel)|solved_here),
                       tokens=offered,symbolic_first=gated,with_early_exit=early,
                       marginal=len(added),marginal_extra=len(added-auto),draw_tokens=n,
                       residual_tokens=n_early,per_new=n_early/len(added-auto) if added-auto else None)
    return points


def report(limit):
    from transformers import AutoTokenizer
    start()
    if not 4<=limit<=32:
        raise ValueError('depth')
    paths=files()
    names=[p.stem for p in paths]
    auto=solved('symbolic')
    if len(auto)!=94 or len(set(names))!=244:
        raise ValueError('control drift')
    wins={}
    costs={}
    timing={}
    for kind in KINDS:
        tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False)
        cases=uniform(kind,tok)
        if sha(json.dumps(cases).encode())!=json.loads((FOUR/'audit.json').read_text())[kind]['digest']:
            raise ValueError('prompt drift')
        rows,timing[kind]=attempts(paths,kind)
        costs[kind,1]={k:v['tokens'] for k,v in rows.items()}
        wins[kind,1]=solved(kind)
        for j in range(2,limit+1):
            if blocked():
                raise SystemExit('stopped')
            mode=f'draw{j}'
            folder,size,n=policy(mode)
            info,valid=arm(kind,mode,cases,tok)
            timing[kind+str(j)]=info
            lengths={}
            for off in range(0,n,size):
                data=json.loads((folder/(kind+'-'+mode)/f'batch-{off}.json').read_text())
                lengths.update({r['name']:r['tokens'] for r in data['rows']})
            if set(lengths)!=set(names[:n]) or sum(lengths.values())!=info['tokens']:
                raise ValueError('bad counts')
            wins[kind,j]=set(valid)
            costs[kind,j]=lengths
    result={'timing':timing}
    for n in (244,64):
        panel=set(names[:n])
        count=min(limit,8) if n==244 else limit
        s=result[n]=dict(symbolic=len(auto&panel),order=sha(json.dumps(names[:n]).encode()))
        methods={k:[(k,j) for j in range(1,count+1)] for k in KINDS}
        methods['balanced']=[(k,j) for j in range(1,count//2+1) for k in KINDS]
        for k,order in methods.items():
            s[k]=curve(order,panel,auto,wins,costs)
            if k!='balanced':
                s['prospective-'+k]=curve(order[1:],panel,auto,wins,costs)
        s['paired']={}
        for j in sorted({1,2,4,8,16,32,count}):
            if j>count:
                break
            w={k:set.union(*(wins[slot] for slot in order[:j]))&panel for k,order in methods.items()}
            s['paired'][j]={'RL-Distill':paired(w['RL'],w['Distill'])}
            if j%2==0:
                for k in KINDS:
                    s['paired'][j]['balanced-'+k]=paired(w['balanced'],w[k])
    return result


if __name__=='__main__':
    print(json.dumps(report(int(sys.argv[1])),indent=2))
