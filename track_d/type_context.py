"""E49. Construct true and masked earlier theorem headers at identical positions."""
from collections import Counter
import json
from .chars import read as alphabet
from .context_draws import support,PANELS
from .context_supply import INPUTS,VISIBLE
from .control import ROOT,start,atomic,blocked
from .data import sha
from .kernel_selector import candidates
from .local_retrieval import panel
from .local_supply import HUMAN,INV,load,prefix,eligible
from .restarts import digest

OUT=ROOT/'type-context'
ARMS=('masked','typed')


def make(a,g,names,p,line):
    if not names:
        return ['',''],0
    if not names.startswith('[') or not names.endswith(']\n'):
        raise ValueError('bad list')
    room=min(128,384-len(a.encode(g)))
    old=names.strip('[]\n').split()
    past=''.join(p.splitlines(keepends=True)[:line-1])
    headers={n:' '.join(src.split()) for n,_,src in candidates(past)}
    for n in old:
        if n not in headers:
            continue
        head=headers[n]
        if ':=' in head or not head or ':' not in head:
            continue
        label='['+n+' '
        tail=']\n'
        left=room-len(a.encode(label+tail))
        encoded=a.encode(head)
        if left<16:
            continue
        # Retain the conclusion when a header does not fit.
        text=head
        if len(encoded)>left:
            for t in range(left-3,left-7,-1):
                try:
                    text='...'+a.decode(encoded[-t:])
                    break
                except UnicodeDecodeError:
                    continue
        num=len(a.encode(text))
        if num>left:
            raise ValueError('too long')
        mask=label+'?'*num+tail
        typed=label+text+tail
        if len(a.encode(mask))!=len(a.encode(typed)) or len(a.encode(typed))>room:
            raise ValueError('budget drift')
        return [mask,typed],1 if text==head else 2
    return [names,names],0


def build():
    start()
    OUT.mkdir(exist_ok=True)
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    a=alphabet()
    prompts=load(VISIBLE/'inputs.json',INPUTS)
    raw,_=support()
    stats={}
    data={}
    for label in ('train',*PANELS):
        view=data[label]=[]
        count=stats[label]=Counter()
        if label=='train':
            def examples():
                for x in prompts:
                    r=rows[x['i']]
                    yield x['i'],r['goal'],x['contexts']['mixed'],prefix(r),r['line']
        else:
            def examples():
                for i,((r,p),z) in enumerate(zip(panel(label),raw[label],strict=True)):
                    if digest(r,p)!=z['site']:
                        raise ValueError('wrong site')
                    yield i,r['goal'],z['context'],p,r['decl_line']
        for i,g,names,p,line in examples():
            if blocked():
                raise SystemExit('paused')
            ctx,mode=make(a,g,names,p,line)
            count[['fallback','full','tail'][mode]]+=1
            count['context']+=len(a.encode(ctx[1]))
            count['positions']+=len(a.encode(ctx[1]+g)[-384:])
            view.append(dict(i=i,ctx=ctx,mode=mode))
        print(label,count,flush=True)
    txt=json.dumps(data)
    if (OUT/'text.json').exists() and (OUT/'text.json').read_text()!=txt:
        raise ValueError('changed contexts')
    atomic(OUT/'text.json',txt)
    summary=dict(digest=sha(txt.encode()),stats=stats,inputs=INPUTS)
    atomic(OUT/'counts.json',json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    build()
