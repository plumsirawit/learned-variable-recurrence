"""E53. Verify packed tokens, independent tail identity, membership, ordering and overlap."""
import json
import torch
from .control import start,blocked,atomic,ROOT
from .data import sha
from .exposure_plan import (OUT,ARMS,SEEDS,ACTION,DENSE,BATCH,WIDTHS,DEF,K,SUB,load,
                            ACTIONS,BLOCKS,reference,materials)
from .train import PAD,END,SEP

DIGEST={29:'23883e1146e1837697de53fc1309c728c19768a79b3b507bba40543cc682baab',
        41:'8473d65b4bd27553866bc8f71e3f6572c70a43be7e55784eab82a01a954d060f'}


def check_cycle(z,lo,size,n):
    if z.min()<lo or z.max()>=lo+size:
        raise ValueError('out of component')
    counts=torch.bincount(z-lo,minlength=size)
    used=counts[counts>0]
    if len(used)!=n or used.max()-used.min()>1:
        raise ValueError('unbalanced repetition')
    for a in z.split(n):
        if a.unique().numel()!=len(a):
            raise ValueError('replacement before exhaustion')


def verify(seed,materials_):
    path=OUT/f'{seed}.pt'
    info=load(path.with_suffix('.json'))
    if (sha(path.read_bytes())!=DIGEST[seed] or info['sha256']!=DIGEST[seed] or
        info['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or info['seed']!=seed):
        raise ValueError('bundle drift')
    b=torch.load(path,weights_only=True,map_location='cpu')
    d=b['data']
    meta,ref=reference(seed,'cpu')
    if (meta['sha256']!=info['prior'] or not d[:ACTIONS+BLOCKS].equal(ref['data'][:ACTIONS+BLOCKS])
        or not all(x.equal(ref['panels'][k]) for k,x in b['panels'].items())):
        raise ValueError('base content')
    del ref
    expected=load(DEF/'tails.json')[str(seed)][str(ACTION)]
    tail=b['draws']['compact'][DENSE:]
    if sha(tail.numpy().tobytes())!=expected['ids_sha'] or tail.max()>=ACTIONS or tail.min()<0:
        raise ValueError('wrong supervised data')
    # Use the final supervised token rows themselves to re-create held-out prompts.
    seq=d[:ACTIONS,0]
    def prompt(x):
        end=x.index(SEP)
        return bytes(torch.tensor(x[:end],dtype=torch.int16).numpy())
    seen={prompt(x.tolist()) for x in seq[tail.unique()]}
    valid=torch.tensor([i for i,r in enumerate(seq) if prompt(r.tolist()) not in seen])
    if len(seen)!=expected['supervised_prompts'] or sha(valid.numpy().tobytes())!=expected['eligible_sha']:
        raise ValueError('visible prompt leakage')
    perm=torch.randperm(len(valid),generator=torch.Generator().manual_seed(700000+seed))
    humans=seq[valid[perm]]
    s=torch.cat([humans,humans.new_full((len(humans),1),END)],dim=1)
    s=s[s!=PAD]
    h=s.unfold(0,513,512)
    if len(h)!=expected['packed']:
        raise ValueError('human block count')
    parts=[d[ACTIONS:ACTIONS+BLOCKS],torch.stack((h[:,:512],h[:,1:]),1),*materials_]
    seen=set()
    lo=ACTIONS
    col=0
    report={}
    for k,part in zip(WIDTHS,parts,strict=True):
        if blocked():
            raise SystemExit('paused')
        ix=[]
        for i,row in enumerate(part[:,0].numpy()):
            key=row.tobytes()
            if key not in seen:
                ix.append(i)
                seen.add(key)
            elif k!='obligations':
                raise ValueError('prior duplicates')
        n=len(ix)
        if (n!=info['sizes'][k] or not d[lo:lo+n].equal(part[ix]) or
            not part[:,0,1:].equal(part[:,1,:-1])):
            raise ValueError('input or label mismatch')
        ordered={}
        for arm in ARMS:
            z=b['draws'][arm][:DENSE,col:col+WIDTHS[k]].reshape(-1)
            count=min(n,len(z))//(4 if arm=='compact' else 1)
            check_cycle(z,lo,n,count)
            ordered[arm]=z[:count]
            if info['components'][arm][k]['unique']!=count:
                raise ValueError('wrong coverage')
        if not ordered['compact'].equal(ordered['broad'][:len(ordered['compact'])]):
            raise ValueError('not nested')
        report[k]=[len(v) for v in ordered.values()]
        col+=WIDTHS[k]
        lo+=n
    if lo!=len(d) or col!=BATCH or d[ACTIONS:].eq(PAD).any():
        raise ValueError('unexpected rows or padding')
    labels=d[:ACTIONS,1].ne(-100).sum(1)
    for arm,z in b['draws'].items():
        if (not z[DENSE:].equal(tail) or int(labels[tail].sum())!=expected['label_count']
                or z.shape!=(DENSE+ACTION,BATCH)):
            raise ValueError('tail mismatch')
    outcome=dict(sha256=DIGEST[seed],coverage=report,supervised=expected['supervised_prompts'],
                 labels=expected['label_count'],blocks=len(seen))
    atomic(OUT/f'{seed}-audit.json',json.dumps(outcome,indent=2))
    print(seed,outcome,flush=True)


if __name__=='__main__':
    start()
    raw=materials()
    for seed in SEEDS:
        verify(seed,raw)
