"""E31. Reconcile constant and binder positions, screen, size and compare raw text."""
from array import array
from collections import Counter
import json
import re
import torch
from .chars import read
from .control import ROOT,atomic,blocked,start
from .data import sha,norm,REV
from .definitions import TEMPLATE,OUT
from .dev import IDENT
from .disjoint import ACTIONS
from .joint_fit import inputs
from .kernel_overlap import spans
from .kernel_pool import index,OUT as KERNEL
from .novel import V2,load
from .proof_terms import program,batches
from .richer import FORBIDDEN
from .terminal import lines
from .train import END
from .verify import LEAN

HEADER=re.compile(r'(?m)^[ \t]*(?:(?:noncomputable|protected|public|nonrec)[ \t]+)*(def|abbrev|instance|class|structure|inductive)\s+$')
MARKERS=re.compile(r'\b(?:partial|unsafe|opaque|syntax|macro|initialize|extern|elab|sorryAx|run_cmd|theorem|lemma|example|import|native_decide|IO|Lean|MetaM|set_option|axiom)\b|(?i:putnam|mini.?f2f|proofnet|olympiad|benchmark|\bimo\d*\b|\baime\d*\b)|#\w+')
DOC=re.compile(r'/--(.*?)-/',re.S)


def extract(src,r):
    a,b,c,d=r['range']
    n,i,m,j=r['nameSpan']
    if not (n==m and (a,b)<(n,i)<(m,j)<=(c,d) and j<=len(src[n-1])):
        return
    name=src[n-1][i:j]
    if not re.fullmatch(IDENT,name) or not (name==r['decl'] or r['decl'].endswith('.'+name)):
        return
    before=src[a-1][b:i] if a==n else src[a-1][b:]+''.join(src[a:n-1])+src[n-1][:i]
    after=src[n-1][i:d] if n==c else src[n-1][i:]+''.join(src[n:c-1])+src[c-1][:d]
    match=HEADER.search(before)
    if not match or match.end()!=len(before) or (match[1] in ('structure','class','inductive'))!=(r['kind']=='inductive'):
        return
    body=(before[match.start():]+after).strip()
    if not body.endswith(after.strip()) or '/-' in body or '--' in body or '"' in body:
        return
    head=before[:match.start()].strip()
    if head and not DOC.fullmatch(head):
        return
    if head.count('/-')>1 or head.count('-/')>1:
        return
    doc=head[3:-2].strip() if head else ''
    return match[1],name,body,doc


def compare(tensor):
    selected=tensor.unfold(0,513,512)[:,:512].contiguous()
    data=spans(selected)
    blocks={r.tobytes() for r in selected.numpy()}
    if len(blocks)!=len(selected):
        raise ValueError('repeated full input')
    m=load(KERNEL/'pool.json')
    if sha((KERNEL/'pool.pt').read_bytes())!=m['data_sha'] or m['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()):
        raise ValueError('kernel or alphabet drift')
    k=torch.load(KERNEL/'pool.pt',weights_only=True,map_location='cpu')
    ids=load(KERNEL/'blocks.json',m['index_sha'])
    kernel=k.unfold(0,513,512)[ids,:512]
    shared=spans(kernel)&data
    result=dict(distinct32=len(data),blocks=len(blocks),kernel32=len(shared),by_seed={})
    for seed in (29,41):
        if blocked():
            raise SystemExit('paused')
        _,b=inputs(seed,'cpu')
        ix=b['draws']['broad'][:-3200].unique()
        pool=b['data'][ix,0]
        if len(pool)!=95652 or ix.min()<ACTIONS:
            raise ValueError('bad reference')
        overlap=spans(pool)&data
        total=sum(r.tobytes() in blocks for q in (pool,kernel) for r in q.numpy())
        result['by_seed'][seed]=dict(mixed32=len(overlap),either32=len(overlap|shared),either512=total)
        del b,pool
    return result


def audit():
    start()
    info=load(OUT/'all.json')
    if (info['reader']!=sha(TEMPLATE.read_bytes()) or info['revision']!=REV or
        info['manifest']!=V2 or info['groups']!=list(range(157))):
        raise ValueError('mismatched reader')
    near,labels=index()
    alpha=read()
    ids=array('h')
    refs=[]
    seen=set()
    kinds=Counter()
    counts=Counter()
    sizes=Counter()
    for j,group in enumerate(batches()):
        if blocked():
            raise SystemExit('paused')
        src={m:(p,lines(p,oid)) for m,p,oid in group}
        data=load(OUT/f'batch-{j}.json')
        if data['key']!=sha(json.dumps([V2,group,program(group,TEMPLATE),REV,str(LEAN)]).encode()):
            raise ValueError('batch identity')
        for r in data['rows']:
            path,lines_=src[r['module']]
            item=extract(lines_,r)
            if not item:
                counts['form']+=1
                continue
            kind,name,body,doc=item
            text=('/-- '+doc+' -/\n' if doc else '')+body
            if FORBIDDEN.search(text) or MARKERS.search(text) or len(text)>8192:
                counts['markers_or_length']+=1
                continue
            if (r['decl'] in labels or name.split('.')[-1] in labels or near(body) or
                near(body.partition(':=')[0]) or (doc and near(doc))):
                counts['overlap']+=1
                continue
            if norm(body) in seen:
                counts['duplicate']+=1
                continue
            seen.add(norm(body))
            tokens=alpha.encode(text)
            if alpha.decode(tokens)!=text:
                raise ValueError('alphabet roundtrip')
            ids.extend(tokens)
            ids.append(END)
            refs.append(dict(file=path,decl=r['decl'],span=r['range'],text=sha(text.encode()),
                             doc=len(alpha.encode(doc)),tokens=len(tokens)+1))
            kinds[kind]+=1
            counts['kept']+=1
            sizes.update(body=len(alpha.encode(body)),prose=len(alpha.encode(doc)),
                         with_prose=int(bool(doc)),long=int(len(tokens)+1>512))
    if sum(counts.values())!=info['counts']['terms'] or not refs:
        raise ValueError('range count')
    summary=dict(manifest=V2,alphabet=sha((ROOT/'alphabet.json').read_bytes()),counts=counts,kinds=kinds,
                 sizes=sizes,positions=len(ids),files=len({r['file'] for r in refs}),
                 token_sha=sha(ids.tobytes()),refs_sha=sha(json.dumps(refs).encode()),
                 overlap=compare(torch.frombuffer(ids,dtype=torch.int16)))
    if (OUT/'audit.json').exists() and load(OUT/'audit.json')!=json.loads(json.dumps(summary)):
        raise ValueError('prior inventory changed')
    atomic(OUT/'sources.json',json.dumps(refs))
    atomic(OUT/'audit.json',json.dumps(summary))
    print(summary)
    return torch.frombuffer(ids,dtype=torch.int16)


if __name__=='__main__':
    audit()
