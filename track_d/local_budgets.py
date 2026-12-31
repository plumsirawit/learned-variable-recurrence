"""D0 E7. Retrospective matched budgets for complete, prospectively checked draws."""
from collections import defaultdict
import json
from .control import start,blocked,ROOT
from .cutoff_report import arm,solved
from .cutoffs import uniform,policy,FOUR
from .data import sha
from .depth_report import KINDS
from .metrics import paired


def serial(seq,budget):
    spent=0
    for tok,ok in seq:
        if spent+tok>budget:
            return budget,False
        spent+=tok
        if ok:
            return spent,True
    return spent,False


def positions(prompts,rows):
    if len(prompts)!=len(rows):
        raise ValueError('wrong batch')
    return len(rows)*(max(map(len,prompts))+max(r['tokens'] for r in rows)-1)


def measure(kind,ref,auto):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False)
    cases=uniform(kind,tok)
    if sha(json.dumps(cases).encode())!=json.loads((FOUR/'audit.json').read_text())[kind]['digest']:
        raise ValueError('wrong panel')
    seq=defaultdict(list)
    wall=work=0
    events=[]
    for j in range(2,9):
        if blocked():
            raise SystemExit('paused')
        mode=f'draw{j}'
        folder,size,n=policy(mode)
        info,valid=arm(kind,mode,cases,tok)
        if n!=244 or info['resumed'] or info!=ref['timing'][kind+str(j)]:
            raise ValueError('ticket changed')
        for off in range(0,n,size):
            batch=json.loads((folder/f'{kind}-{mode}'/f'batch-{off}.json').read_text())
            work+=positions([c['prompt'] for c in cases[off:off+size]],batch['rows'])
            for row in batch['rows']:
                p=row['name']
                rec=json.loads((folder/f'{kind}-{mode}'/f'{p}.json').read_text())
                seq[p].append((row['tokens'],p in valid))
                events.append((p,p in valid,wall+rec['elapsed'],work,
                               rec['first']['seconds']+(rec['again'] or {}).get('seconds',0)))
        wall+=info['wall_s']
    complete={p for p,v in seq.items() if any(ok for _,ok in v)}
    final=ref['244']['prospective-'+kind]['7']
    if (len(seq)!=244 or any(len(v)!=7 for v in seq.values()) or len(complete)!=final['verified']
        or len(complete-auto)!=final['extra'] or sum(t for v in seq.values() for t,_ in v)!=final['tokens']):
        raise ValueError('inconsistent depth')
    out=dict(wall_s=wall,positions=work,complete=len(complete),budgets={})
    sets={}
    def record(key,won,**cost):
        sets[key]=won
        out['budgets'][key]=dict(verified=len(won),extra=len(won-auto),**cost)
    for h in (1,2,3,3.5):
        done=[x for x in events if x[2]<=3600*h]
        record(f'{h}h',{p for p,ok,*_ in done if ok},finished=len(done))
    for m in (1,2,4,6):
        done=[x for x in events if x[3]<=m*1000000]
        record(f'{m}M',{p for p,ok,*_ in done if ok},positions=max(x[3] for x in done),
               attempts=len(done),lean_s=sum(x[-1] for x in done))
    for t in (4096,8192,12288,16384):
        results={p:serial(v,t) for p,v in seq.items()}
        record(str(t),{p for p,(_,ok) in results.items() if ok},spent=sum(n for n,_ in results.values()),
               gated=sum(n for p,(n,_) in results.items() if p not in auto))
    return out,sets


if __name__=='__main__':
    start()
    auto=solved('symbolic')
    if len(auto)!=94:
        raise ValueError('controls')
    ref=json.loads((ROOT/'depth-8.json').read_text())
    data={}
    sets={}
    for kind in KINDS:
        data[kind],sets[kind]=measure(kind,ref,auto)
    data['paired']={k:paired(s,sets['Distill'][k]) for k,s in sets['RL'].items()}
    print(json.dumps(data,indent=2))
