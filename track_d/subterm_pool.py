"""E50. Screen printed obligations before measuring dense training supply."""
from array import array
from collections import Counter
from hashlib import sha256
import json
import re
import sys
import torch

from .chars import read
from .control import ROOT,blocked,start,atomic
from .data import norm,sha
from .kernel_pool import index,FORBIDDEN
from .subterms import OUT,SOURCE,REV,TEMPLATE,V2,inventory,load
from .supply_confirm import exclusions,prompt,MARKER
from .train import END,SEP

BAD=re.compile(r'⋯|…|<failed|<not-available|\[anonymous\]|_private|\?[mu]\.|#eval|\x00')


def fingerprint(ids):
    return sha256(array('h',ids).tobytes()).digest()


def classify(g,b):
    if '⊢' not in g or not g.strip() or not b.strip() or len(g)+len(b)>4096:
        return 'structure'
    if '✝' in b or BAD.search(g+b):
        return 'printer'
    if any(f.search(t) for f in (MARKER,FORBIDDEN) for t in (g,b)):
        return 'marker'
    return 'review'


def prepare(mode):
    start()
    meta,approved=inventory()
    m=load(OUT/(mode+'.json'))
    expected={'sample':[0,32,64,96,128,156],'all':list(range(157))}[mode]
    if (m['indices']!=expected or m['template']!=sha(TEMPLATE.read_bytes()) or
        m['source']!=SOURCE or m['revision']!=REV or meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())):
        raise ValueError('source drift')
    a=read()
    near,labels=index()
    forbidden={fingerprint(x) for x in exclusions(a)}
    trace=load(ROOT/'data-v2/trace_manifest.json',V2)
    previous={fingerprint(prompt(a,g)) for g,t in load(ROOT/'data-v2/pairs.json',trace['pairs_sha256'])}
    prior=set()
    normalized=set()
    parents=set()
    conclusions=set()
    bodies=set()
    stream=array('h')
    refs=[]
    stats=Counter()
    tally=Counter()
    for j,h in zip(m['indices'],m['inputs'],strict=True):
        if blocked():
            raise SystemExit('paused')
        batch=load(OUT/f'batch-{j}.json',h)
        if set(batch['records'])!=set(approved[j]):
            raise ValueError('incomplete batch')
        for name,v in batch['records'].items():
            if blocked():
                raise SystemExit('paused')
            if name in labels or name.rsplit('.',1)[-1] in labels or v['decl']!=name:
                raise ValueError('unapproved source')
            for i,(g,b) in enumerate(v['pairs']):
                why=classify(g,b)
                if why!='review':
                    tally[why]+=1
                    continue
                full=a.encode(g)
                key=fingerprint(full[-384:])
                ng=sha(norm(g).encode())
                conclusion=g.rsplit('⊢',1)[-1].strip()
                if key in forbidden or near(g) or near(conclusion):
                    tally['overlap']+=1
                    continue
                if key in previous:
                    tally['prior_action']+=1
                    continue
                if key in prior or ng in normalized:
                    tally['duplicate']+=1
                    continue
                prior.add(key)
                normalized.add(ng)
                tail=a.encode(b)
                refs.append([j,name,i,len(stream),len(full),len(tail)])
                stream.extend(full)
                stream.append(SEP)
                stream.extend(tail)
                stream.append(END)
                parents.add((j,name))
                conclusions.add(sha(norm(conclusion).encode()))
                bodies.add(sha(norm(b).encode()))
                stats.update(goal=len(full),body=len(tail),inaccessible_goal=int('✝' in g),
                             over512=int(len(full)+len(tail)+2>512),short_action=int(len(tail)<=127))
                tally['kept']+=1
        if j%32==0:
            print(j,len(stream),tally,flush=True)
    if sum(tally.values())!=m['stats']['pairs'] or len(refs)!=len(prior) or len(stream)!=stats['goal']+stats['body']+2*len(refs):
        raise ValueError('incomplete coverage')
    lengths=sorted(g+b+2 for *_,g,b in refs)
    data=torch.frombuffer(stream,dtype=torch.int16)
    blocks=data.unfold(0,513,512)
    distinct={}
    for i,row in enumerate(blocks[:,:512].numpy()):
        distinct.setdefault(row.tobytes(),i)
    report=dict(parent=SOURCE,source=sha((OUT/(mode+'.json')).read_bytes()),alphabet=meta['alphabet'],
        n=len(refs),parents=len(parents),conclusions=len(conclusions),bodies=len(bodies),stats=stats,
        p50=lengths[len(refs)//2],p95=lengths[int(len(refs)*.95)],counts=tally,positions=len(stream),
        blocks=len(blocks),unique=len(distinct),dense=len(distinct)*512)
    if mode=='all':
        if blocked() or (OUT/'pool.json').exists():
            raise SystemExit('preserve existing')
        tmp=OUT/'pool.tmp'
        torch.save(data,tmp)
        tmp.replace(OUT/'pool.pt')
        report['sha256']=sha((OUT/'pool.pt').read_bytes())
        for key,val in [('blocks',list(distinct.values())),('sources',refs)]:
            txt=json.dumps(val)
            report[key+'_sha']=sha(txt.encode())
            atomic(OUT/(key+'.json'),txt)
    atomic(OUT/('pool.json' if mode=='all' else 'sample-pool.json'),json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    prepare(sys.argv[1])
