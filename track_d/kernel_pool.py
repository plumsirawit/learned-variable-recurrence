"""E29. Account for all source IDs, filter renderings and audit the precision of reuse counts."""
from array import array
from collections import Counter
import json
import os
import re
import torch

from .chars import read
from .control import ROOT, SHARED, start, atomic, blocked
from .data import sha, norm, overlap_index, REV
from .kernel_text import approved, OUT, TEMPLATE, RICH, FORBIDDEN, V2, load
from .train import END
from .valid import files


def index():
    dev=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(dev)!=load(ROOT/'data_summary.json')['dev_sha']:
        raise ValueError('dev drift')
    paths=files()
    mini=[dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in paths]
    rows=list(map(json.loads,dev.splitlines()))
    return overlap_index(rows+mini),{p.stem for p in paths}|{r['decl'] for r in rows}


def screening(name,code,near,labels):
    head='theorem '+name+' : '
    statement,sep,proof=code.removeprefix(head).partition(' := ')
    if not code.startswith(head) or not statement or not sep or not proof:
        raise ValueError('broken render')
    if (FORBIDDEN.search(code) or re.search(r'(?i)putnam|proofnet|mini.?f2f|sorry|_private|✝|\?[mu]\.|#eval',code)):
        return 'markers',None
    if name in labels or name.split('.')[-1] in labels or near(statement):
        return 'overlap',None
    return 'keep',sha(norm(statement).encode())


def pool():
    start()
    manifest=load(OUT/'all.json')
    if (manifest['template']!=sha(TEMPLATE.read_bytes()) or manifest['revision']!=REV or
        manifest['manifest']!=V2 or manifest['groups']!=list(range(157))):
        raise ValueError('source identity')
    wanted=approved()
    near,labels=index()
    alpha=read()
    rich=load(RICH/'summary.json')
    if sha((ROOT/'alphabet.json').read_bytes())!=rich['alphabet']:
        raise ValueError('alphabet drift')
    tally=Counter()
    files_seen=set()
    seen=set()
    stream=array('h')
    refs=[]
    inputs=[]
    for j in manifest['groups']:
        if blocked():
            raise SystemExit('paused')
        raw=(OUT/f'batch-{j}.json').read_bytes()
        inputs.append(sha(raw))
        records=json.loads(raw)['records']
        for name,r in records.items():
            file=r['module'].replace('.','/')+'.lean'
            wanted.remove((file,r['line'],r['source']))
            if r['flag']!='retained':
                tally[r['flag']]+=1
                continue
            code=r['code']
            if sha(code.encode())!=r['rendered']:
                raise ValueError('changed candidate')
            why,key=screening(name,code,near,labels)
            if why!='keep':
                tally[why]+=1
                continue
            if key in seen:
                tally['duplicate']+=1
                continue
            seen.add(key)
            files_seen.add(file)
            ids=alpha.encode(code)+[END]
            if alpha.decode(ids[:-1])!=code:
                raise ValueError('encoding mismatch')
            refs.append(dict(group=j,name=name,source=r['source'],rendered=r['rendered'],tokens=len(ids),
                             offset=len(stream)))
            stream.extend(ids)
            tally['kept']+=1
        if j%32==0:
            print(j,len(wanted),len(stream),flush=True)
    if wanted or sum(tally.values())!=66972 or manifest['stats']['terms']!=66972:
        raise ValueError(('source coverage',len(wanted),tally))
    if blocked() or (OUT/'pool.json').exists():
        raise SystemExit('stopped or preserve existing pool')
    lengths=sorted(r['tokens'] for r in refs)
    data=torch.frombuffer(stream,dtype=torch.int16)
    blocks=data.unfold(0,513,512)
    n=len(blocks)
    keys=[row.tobytes() for row in blocks[:,:512].numpy()]
    # Different continuations can share an input. Retain the first full input only.
    first={}
    for i,key in enumerate(keys):
        first.setdefault(key,i)
    keep=list(first.values())
    selected=json.dumps(keep)
    atomic(OUT/'blocks.json',selected)
    text=json.dumps(refs)
    atomic(OUT/'sources.json',text)
    tmp=OUT/'pool.tmp'
    torch.save(data,tmp)
    tmp.replace(OUT/'pool.pt')
    summary=dict(inputs=inputs,manifest=V2,reader=manifest['template'],alphabet=rich['alphabet'],
                 refs_sha=sha(text.encode()),data_sha=sha((OUT/'pool.pt').read_bytes()),counts=tally,
                 files=len(files_seen),tokens=len(stream),raw_blocks=n,blocks=len(keep),positions=len(keep)*512,
                 index_sha=sha(selected.encode()),
                 p50=lengths[len(lengths)//2],p95=lengths[int(.95*len(lengths))],
                 over512=sum(n>512 for n in lengths))
    atomic(OUT/'pool.json',json.dumps(summary,indent=2))
    print({k:v for k,v in summary.items() if k!='inputs'})


if __name__=='__main__':
    pool()
