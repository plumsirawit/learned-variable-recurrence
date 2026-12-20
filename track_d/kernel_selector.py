"""E43. Learn which earlier theorems occur in a compiled proof from lexical overlap."""
from collections import Counter,defaultdict
from functools import lru_cache
import gzip
import json
import math
import re
import torch

from .chars import read as alphabet
from .control import ROOT,SHARED,atomic,blocked,start
from .data import REV,sha
from .dev import IDENT
from .kernel_pool import index
from .kernel_text import approved
from .lexical_rank import pieces,grams,overlap
from .local_retrieval import features
from .novel import load,V2
from .pair_control import fit
from .proof_terms import batches,program,OUT as TERMS
from .richer import extract,FORBIDDEN
from .supply_confirm import prompt,exclusions,MARKER
from .terminal import lines
from .verify import LEAN

OUT=ROOT/'kernel-selector'
HEAD=re.compile(r"(?m)^[ \t]*(?:@\[[^\n]*?\][ \t]*)?(?:(?:private|protected|public)[ \t]+)*(?:theorem|lemma)[ \t]+("+IDENT+r")(?=[\s:({\[])")
WIDTHS={'name':8,'full':18}


def candidates(past):
    found=list(HEAD.finditer(past))
    seen=set()
    for j in reversed(range(len(found))):
        m=found[j]
        name=m[1]
        if name in seen:
            continue
        seen.add(name)
        if len(seen)>64:
            return
        stop=found[j+1].start() if j+1<len(found) else len(past)
        text,sep,_=past[m.end():min(m.end()+1024,stop)].partition(':=')
        if not sep or not text.strip() or '--' in text or '/-' in text or FORBIDDEN.search(name+text) or MARKER.search(name+text):
            continue
        yield name,past.count('\n',0,m.start())+1,text.strip()


@lru_cache(maxsize=4096)
def vocab(text):
    terms=features(text)
    parts=set().union(*(pieces(t) for t in terms))
    return terms,parts,grams(text)


def ratios(a,b):
    return [overlap(a,b),len(a&b)/max(len(a),1),len(a&b)/max(len(b),1)]


def vector(goal,entry,j):
    name,_,header=entry
    g=goal.rsplit('⊢',1)[-1]
    words,parts,tri=vocab(g)
    hwords,hparts,htri=vocab(header)
    leaf=name.split('.')[-1]
    return [1/(j+1),math.log1p(j)/math.log(64),int(j==0),min(len(name)/64,1),
            int('.' in name),int(leaf in {w.split('.')[-1] for w in words}),
            overlap(parts,pieces(name)),overlap(tri,grams(name)),
            *ratios(words,hwords),*ratios(parts,hparts),overlap(tri,htri),
            overlap(vocab(goal)[0],hwords),overlap(vocab(goal)[1],hparts),min(len(header)/512,1)]


def records(stats):
    refs=approved()
    m=load(ROOT/'data-v2/trace_manifest.json',V2)
    hashes={p:h for p,_,h in m['inputs']}
    pairs=set(map(tuple,load(ROOT/'data-v2/pairs.json',m['pairs_sha256'])))
    near,labels=index()
    alpha=alphabet()
    forbidden=exclusions(alpha)
    seen=set()
    for j,group in enumerate(batches()):
        if blocked():
            raise SystemExit('stopped')
        batch=load(TERMS/f'batch-{j}.json')
        if batch['key']!=sha(json.dumps([V2,group,program(group),REV,str(LEAN)]).encode()):
            raise ValueError('kernel batch drift')
        by=defaultdict(list)
        for t in batch['rows']:
            by[t['module']].append(t)
        for mod,rel,oid in group:
            raw=(SHARED/'traces'/(rel.replace('/','__')+'.json.gz')).read_bytes()
            if sha(raw)!=hashes[rel]:
                raise ValueError('trace drift')
            actions=json.loads(gzip.decompress(raw))['tactics']
            goals={(t['decl_line'],t['decl']):(t['goals'],t['tactic'].strip()) for t in actions
                   if t['first'] and t['decl_kind'] in ('theorem','lemma')}
            src=lines(rel,oid)
            identities=defaultdict(list)
            accepted=[]
            for t in by[mod]:
                z=extract(src,t)
                if not z:
                    continue
                body,statement,_,line,name=z
                identity=rel,line,sha(body.encode())
                if identity not in refs:
                    continue
                refs.remove(identity)
                stats['approved']+=1
                item=goals.get((line,name))
                if item and item not in pairs:
                    raise ValueError('unapproved goal')
                if (name in labels or name.split('.')[-1] in labels or t['decl'] in labels or
                    MARKER.search(rel+' '+body) or near(statement)):
                    stats['excluded']+=1
                    continue
                identities[name,line].append(t['decl'])
                if item:
                    accepted.append((t,line,name,item[0]))
            for t,line,name,g in accepted:
                if blocked():
                    raise SystemExit('paused')
                h=prompt(alpha,g)
                if h in forbidden or h in seen or MARKER.search(g) or near(g):
                    stats['goals_excluded']+=1
                    continue
                seen.add(h)
                stats['goals']+=1
                deps=set(t['premises'])
                if not deps:
                    continue
                seq=list(candidates(''.join(src[:line-1])))
                labeled=[]
                for k,entry in enumerate(seq):
                    n,num,_=entry
                    q=identities.get((n,num),[])
                    if len(q)==1 and n!=name:
                        labeled.append((k,entry,q[0] in deps))
                pos=sum(v for _,_,v in labeled)
                if not pos:
                    continue
                stats['any']+=1
                if pos==len(labeled):
                    continue
                split='hold' if int(sha(('E43/'+rel).encode()),16)%10==0 else 'fit'
                stats[split]+=1
                yield split,rel,line,[vector(g,e,k) for k,e,_ in labeled],[ok for _,_,ok in labeled]
        if j%20==0:
            print(j,stats,flush=True)
    if refs or stats['approved']!=66972:
        raise ValueError('missing E16 identities')


def pairs(data):
    diff=[]
    weights=[]
    for _,_,xs,ys in data:
        x=torch.tensor(xs,dtype=torch.double)
        labels=torch.tensor(ys,dtype=torch.bool)
        delta=(x[labels,None,:]-x[~labels][None,:,:]).flatten(0,1)
        diff.append(delta)
        weights.extend([1/len(delta)]*len(delta))
    return torch.cat(diff),torch.tensor(weights,dtype=torch.double)/len(data)


def ordering(x,arm,models):
    if arm=='recent':
        return list(range(len(x)))
    if arm=='overlap':
        return sorted(range(len(x)),key=lambda j:x[j][8],reverse=True)
    b=models[arm]['coef']
    return sorted(range(len(x)),key=lambda j:sum(a*c for a,c in zip(x[j],b)),reverse=True)


def measure(data,models):
    result={}
    for arm in ['recent','overlap',*WIDTHS]:
        ranks=[next(j for j,k in enumerate(ordering(xs,arm,models),1) if ys[k]) for _,_,xs,ys in data]
        result[arm]=dict(hits=[sum(r<=n for r in ranks) for n in (1,2,4,8)],mrr=sum(1/r for r in ranks)/len(data))
    return dict(n=len(data),files=len({row[0] for row in data}),slates=sum(len(row[2]) for row in data),arms=result)


def main():
    start()
    OUT.mkdir(exist_ok=True)
    stats=Counter()
    data=defaultdict(list)
    for key,rel,line,x,y in records(stats):
        if any(len(row)!=WIDTHS['full'] for row in x):
            raise ValueError('features')
        data[key].append((rel,line,x,y))
    if {t[0] for t in data['fit']}&{t[0] for t in data['hold']} or len(data['fit'])<500:
        raise ValueError('insufficient or overlapping files')
    x,w=pairs(data['fit'])
    trained={arm:fit(x[:,:n],w) for arm,n in WIDTHS.items()}
    result=dict(counts=stats,source=V2,digest=sha(json.dumps(data).encode()),pairs=len(w),models=trained,
                results={key:measure(rows,trained) for key,rows in data.items()})
    atomic(OUT/'training.json',json.dumps(result,indent=2))
    print(result,flush=True)


if __name__=='__main__':
    main()
