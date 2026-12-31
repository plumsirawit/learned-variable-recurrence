"""Reconstruct the goal stream from raw row IDs and compare actual prompt tokens."""
import json
import torch
from .control import start, atomic, blocked
from .data import sha
from .disjoint import OUT, ACTIONS, BLOCKS, UNIT, TAIL, SEEDS
from .joint_audit import distinct
from .train import PAD, END, SEP


def audit(seed):
    start()
    path=OUT/f'{seed}.pt'
    meta=json.loads(path.with_suffix('.json').read_text())
    if sha(path.read_bytes())!=meta['sha256']:
        raise ValueError('drift')
    data=torch.load(path,weights_only=True,map_location='cpu')
    table=data['data']
    ids=data['draws']
    tail=ids['repeat'][-TAIL:]
    h=table[ACTIONS+BLOCKS:]
    if len(h)!=UNIT*9 or not h[:-1,1,-1].equal(h[1:,0,0]) or not h[:,1,:-1].equal(h[:,0,1:]):
        raise ValueError('stream mismatch')
    source=table[:ACTIONS,0].numpy()
    def split(i):
        words=source[i]
        offset=int((words==SEP).argmax())
        if words[offset]!=SEP:
            raise ValueError('separator')
        return words[:offset].tobytes(),words[words!=PAD].tobytes()
    protected={split(j)[0] for j in tail.unique().tolist()}
    buf=bytearray()
    for i,j in enumerate(data['h_rows'].tolist()):
        if i%2048==0 and blocked():
            raise SystemExit('stopped')
        prompt,text=split(j)
        if prompt in protected:
            raise ValueError('supervised prompt in H')
        buf.extend(text)
        buf.extend(END.to_bytes(2,'little'))
    actual=h[:,0].contiguous().numpy().tobytes()+int(h[-1,1,-1]).to_bytes(2,'little')
    if actual!=buf[:len(actual)]:
        raise ValueError('reconstructed H mismatch')
    report=dict(supervised_prompts=len(protected),prompt_collisions=0,stream_sha=sha(actual))
    spans={}
    for mode in ('repeat','narrow','broad','long'):
        x=ids[mode]
        if not x[-TAIL:].equal(tail):
            raise ValueError('tail mismatch')
        prefix=x[:-TAIL].unique()
        spans[mode]=set(prefix.tolist())
        if mode=='long':
            continue
        b=table[prefix,0]
        report[mode]=dict(positions=b.numel(),unique={w:distinct(b,w) for w in (32,64,512)})
    if not spans['narrow']<spans['broad']==spans['long']:
        raise ValueError('not nested')
    print(seed,report,flush=True)
    atomic(OUT/f'{seed}-audit.json',json.dumps(report,indent=2))


if __name__=='__main__':
    for seed in SEEDS:
        audit(seed)
