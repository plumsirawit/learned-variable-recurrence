"""E16 approved formal language, whole proof and kernel premise corpora."""
from collections import Counter,defaultdict
import gzip
import json
import re
import textwrap
import time
from pathlib import Path
import torch
from .chars import read
from .control import ROOT,SHARED,start,atomic,blocked
from .data import norm,sha,overlap_index
from .dev import IDENT
from .novel import V2,load
from .proof_terms import OUT as KERNEL,TEMPLATE,batches,program
from .terminal import lines
from .train import END,SEP
from .valid import files

OUT=ROOT/'rich'
DECL=re.compile(r'(?m)^\s*(?:theorem|lemma)\s+('+IDENT+r')(?=[\s:({\[])')
FORBIDDEN=re.compile(r'\b(?:sorry|admit|sorryAx|axiom|unsafe|native_decide|run_tac)\b|putnambench|miniF2F',re.I)


def extract(source,r):
    a,b,c,d=r['range']
    raw=(source[a-1][b:d] if a==c else source[a-1][b:]+''.join(source[a:c-1])+source[c-1][:d])
    # Remove leading attributes/docstrings before the declaration. Reject ambiguous forms.
    ms=list(DECL.finditer(raw))
    if len(ms)!=1:
        return None
    m=ms[0]
    name=m[1]
    if not (r['decl']==name or r['decl'].endswith('.'+name)):
        return None
    line=a+raw[:m.start(1)].count('\n')
    text=raw[m.start():].strip()
    header,sep,proof=text.partition(':=')
    if not sep or FORBIDDEN.search(text) or '/-' in text or '--' in text:
        return None
    if any(header.count(x)!=header.count(y) for x,y in ('[]','()','{}','⦃⦄')):
        return None
    statement=header[DECL.match(header).end():].strip()
    if not statement or not proof.strip() or '=>' in header:
        return None
    return text,statement,proof.strip(),line,name


def target(chars,g,a):
    t=chars.encode(a)
    if not t or len(t)>255:
        return None
    p=chars.encode(g)[-min(384,511-len(t)):]+[SEP]
    return p+t,[-100]*(len(p)-1)+t+[END]


def stream():
    manifest=load(ROOT/'data-v2/trace_manifest.json',V2)
    pairs=set(map(tuple,load(ROOT/'data-v2/pairs.json',manifest['pairs_sha256'])))
    traces={p:h for p,oid,h in manifest['inputs']}
    raw=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(raw)!=manifest['dev_sha']:
        raise ValueError('dev mismatch')
    mini=[dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in files()]
    overlap=overlap_index(list(map(json.loads,raw.splitlines()))+mini)
    counts=Counter()
    seen=set()
    info=load(KERNEL/'summary.json')
    if info['reader']!=sha(TEMPLATE.read_bytes()) or info['manifest']!=V2:
        raise ValueError('kernel extractor changed')
    for j,part in enumerate(batches()):
        if blocked():
            raise SystemExit('paused')
        from .verify import LEAN
        from .data import REV
        batch=load(KERNEL/f'batch-{j}.json')
        if batch['key']!=sha(json.dumps([V2,part,program(part),REV,str(LEAN)]).encode()):
            raise ValueError('batch mismatch')
        by_module=defaultdict(list)
        for r in batch['rows']:
            by_module[r['module']].append(r)
        for mod,rel,oid in part:
            src=lines(rel,oid)
            buf=(SHARED/'traces'/(rel.replace('/','__')+'.json.gz')).read_bytes()
            if sha(buf)!=traces[rel]:
                raise ValueError('trace drift')
            actions=json.loads(gzip.decompress(buf))['tactics']
            goals={(t['decl_line'],t['decl']):(t['goals'],t['tactic'].strip()) for t in actions
                   if t['first'] and t['decl_kind'] in ('theorem','lemma')}
            for r in by_module[mod]:
                counts['raw']+=1
                parts=extract(src,r)
                if not parts:
                    counts['unsupported']+=1
                    continue
                text,statement,proof,n,name=parts
                if overlap(statement):
                    counts['near']+=1
                    continue
                k=norm(statement)
                if k in seen:
                    counts['duplicate']+=1
                    continue
                item=goals.get((n,name))
                if item and item not in pairs:
                    counts['excluded_trace']+=1
                    continue
                seen.add(k)
                g=item[0] if item else None
                counts['formal']+=1
                counts['aligned']+=bool(g)
                yield (text,proof,g,r['premises'],rel,n,item[1] if g else None)
        if j%25==0:
            print(j,counts,flush=True)
    if counts['raw']!=info['counts']['terms']:
        raise ValueError('missing records')
    atomic(OUT/'filter.json',json.dumps(counts))


def prepare():
    start()
    OUT.mkdir(exist_ok=True)
    t=time.monotonic()
    chars=read()
    ids=[]
    entries={'proof':[],'premise':[]}
    refs=[]
    seen=set()
    counts=Counter()
    for text,proof,g,premises,path,line,first in stream():
        x=chars.encode(text)+[END]
        ids.extend(x)
        ref=dict(file=path,line=line,text=sha(text.encode()),tokens=len(x))
        refs.append(ref)
        if not g:
            continue
        if re.match(r'by\s',proof):
            y=textwrap.dedent(proof[2:].strip('\n')).strip()
            example=target(chars,g,y)
            if example and (g,y) not in seen:
                entries['proof'].append(example)
                seen.add((g,y))
                counts['longer_than_opener']+=y!=first
                counts['multiline']+='\n' in y
                ref['proof']=len(entries['proof'])-1
        # Whole dependency lists only. No claim that every premise is a user-visible name.
        deps=sorted({q for q in premises if re.fullmatch(IDENT,q) and not FORBIDDEN.search(q)})
        if deps:
            y=' '.join(deps)
            example=target(chars,'[premises]\n'+g,y)
            if example and (g,y,'p') not in seen:
                entries['premise'].append(example)
                seen.add((g,y,'p'))
                ref['premise']=len(entries['premise'])-1
    n=(len(ids)-1)//512
    lang=torch.tensor(ids[:512*n+1],dtype=torch.int16)
    stats=dict(filter=load(OUT/'filter.json'),chars=chars.size,counts=counts,formal_tokens=len(ids),
               language_blocks=n,files=len({r['file'] for r in refs}),manifest=V2,alphabet=sha((ROOT/'alphabet.json').read_bytes()))
    result={'lang':lang}
    from .gpu_fit import pack
    for k,v in entries.items():
        data,lens=pack(v)
        result[k]=data
        result[k+'_lengths']=lens
        stats[k]=dict(n=len(v),targets=int((data[:,1]!=-100).sum()),positions=int(lens.sum()),
                      p50=int(lens.median()),p95=int(torch.quantile(lens.float(),.95)))
    if blocked():
        raise SystemExit('paused')
    tmp=OUT/'pools.tmp'
    torch.save(result,tmp)
    tmp.replace(OUT/'pools.pt')
    stats['pools_sha']=sha((OUT/'pools.pt').read_bytes())
    body=json.dumps(refs)
    atomic(OUT/'sources.json',body)
    stats['source_sha']=sha(body.encode())
    stats['wall_s']=time.monotonic()-t
    atomic(OUT/'summary.json',json.dumps(stats,indent=2))
    print(stats)


if __name__=='__main__':
    prepare()
