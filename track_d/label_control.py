"""E58. Vary only the last four label choices in the E46 L adaptation."""
import json
import torch

from .context_adapt import inputs as original,BIND as OLD,SEEDS,STEPS
from .context_supply import INPUTS,VISIBLE,POOL,HUMAN,INV,load,digest,paired,alphabet
from .control import ROOT,start,atomic,blocked
from .data import sha
from .density_data import stream
from .gpu_fit import pack
from .policy_fit import validate
from .recipe_data import fixed
from .train import PAD

OUT=ROOT/'label-control'
ARMS=('uniform','same')
COUNT=14439


def mapping():
    # Reconstruct the full source-to-row relation independently of tensor equality.
    pairs=load(POOL/'pairs-16384.json',validate()['audit']['pairs'])
    rows=load(HUMAN/'sources.json',INV)
    base=load(VISIBLE/'inputs.json',INPUTS)
    human={r['i']:k for k,r in enumerate(base)}
    if len(human)!=len(base) or len(base)!=COUNT:
        raise ValueError('training drift')
    selected=[]
    same=[]
    checks=[]
    a=alphabet()
    n_identical=0
    for entry in pairs:
        if blocked():
            raise SystemExit('paused')
        i=entry['i']
        if i not in human:
            continue
        j=human[i]
        selected.append(i)
        rec=load(POOL/f'{i}.json')
        r=rows[i]
        ctx=base[j]['contexts']['mixed']
        if rec['source']!=digest(r):
            raise ValueError('wrong candidate')
        for slot in entry['pos']:
            text=rec['actions'][slot]
            same.append(j)
            n_identical+=text==r['action']
            checks.extend([paired(a,r['goal'],t,ctx)[1] for t in (r['action'],text)])
    if len(selected)!=925 or len(same)!=1074 or digest(selected)!=validate()['identities']:
        raise ValueError('unmatched inventory')
    return torch.tensor(same),fixed(pack(checks)[0]),n_identical


def schedules(seed,ids,mapping):
    if (ids.shape!=(STEPS,32) or ids[:,:28].min()<0 or ids[:,:28].max()>=COUNT
            or ids[:,28:].min()<COUNT or ids[:,28:].max()>=COUNT+len(mapping)):
        raise ValueError('control mismatch')
    draws={k:ids.clone() for k in ARMS}
    draws['same'][:,28:]=mapping[ids[:,28:]-COUNT]
    g=torch.Generator().manual_seed(580000+seed)
    draws['uniform'][:,28:]=stream(COUNT,4*STEPS,g).view(STEPS,4)
    return draws


def exposure(x,ids):
    y=x[:,1].ne(-100).sum(1)
    return dict(schedule=sha(ids.numpy().tobytes()),targets=int(y[ids].sum()),last=int(y[ids[:,28:]].sum()),
                positions=int(x[:,0].ne(PAD).sum(1)[ids].sum()),sites=int(ids[:,28:].unique().numel()))


def prepare():
    start()
    OUT.mkdir(exist_ok=True)
    idx,pairs,same=mapping()
    result=dict(verified=OLD,mapping=sha(idx.numpy().tobytes()),identical=same,seeds={})
    for seed in SEEDS:
        meta,b,ids=original(seed)
        draws=schedules(seed,ids,idx)
        x=b['L']
        if not torch.equal(x[idx],pairs[::2]) or not torch.equal(x[COUNT:],pairs[1::2]):
            raise ValueError('training row drift')
        draws['verified']=ids
        z=result['seeds'][seed]={k:exposure(x,i) for k,i in draws.items()}
        z['same']['unchanged']=int(x[ids[:,28:].flatten()].eq(x[draws['same'][:,28:].flatten()]).flatten(1).all(1).sum())
        print(seed,z,flush=True)
    result['same_rows']=idx.tolist()
    dest=OUT/'plan.json'
    payload=json.dumps(result,indent=2)
    if dest.exists() and dest.read_text()!=payload:
        raise ValueError('manifest changed')
    atomic(dest,payload)
    print('identical',same,sha(dest.read_bytes()))


if __name__=='__main__':
    prepare()
