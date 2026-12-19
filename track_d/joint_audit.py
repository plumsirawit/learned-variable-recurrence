"""Measure repeated aligned spans and direct reuse of later action demonstrations."""
import json
import torch
from .control import start, blocked, atomic
from .data import sha
from .joint_data import OUT, SEEDS, TAIL
from .train import PAD


def distinct(blocks,width):
    seen=set()
    for i in range(0,len(blocks),2048):
        if blocked():
            raise SystemExit('stopped')
        raw=blocks[i:i+2048].contiguous().numpy().astype('<i2',copy=False).tobytes()
        stride=2*width
        for j in range(0,len(raw),stride):
            seen.add(raw[j:j+stride])
    return len(seen)


def covered(rows,lengths,mask):
    # Inclusive H source spans, excluding the appended boundary at end of row.
    starts=(lengths+1).cumsum(0)-lengths-1
    ends=starts+lengths-1
    lo,hi=starts//512,ends//512
    safe=hi.clamp_max(len(mask)-1)
    full=(hi<len(mask)) & mask[lo.clamp_max(len(mask)-1)] & mask[safe]
    # All rows have <=512 positions. At most two H blocks can be involved.
    same=lo==hi
    intact=full & same
    return rows[full],rows[intact]


def audit(seed):
    start()
    path=OUT/f'{seed}.pt'
    info=json.loads(path.with_suffix('.json').read_text())
    if info['sha256']!=sha(path.read_bytes()):
        raise ValueError('data drift')
    bundle=torch.load(path,weights_only=True,map_location='cpu')
    d=bundle['data']
    rows=bundle['h_rows']
    lengths=d[rows,0].ne(PAD).sum(-1)
    counts={}
    for mode in ('repeat','narrow','broad'):
        x=bundle['draws'][mode]
        used=x[:-TAIL].unique()
        h=used[used>=223421+31884]-(223421+31884)
        mask=torch.zeros(3*31884,dtype=torch.bool)
        mask[h]=True
        full,intact=covered(rows,lengths,mask)
        tail=set(x[-TAIL:].unique().tolist())
        blocks=d[used,0]
        spans={w:distinct(blocks,w) for w in (32,64,512)}
        counts[mode]=dict(blocks=len(used),positions=blocks.numel(),distinct_spans=spans,
                          tail=len(tail),full=len(full),tail_full=len(tail.intersection(full.tolist())),
                          tail_intact=len(tail.intersection(intact.tolist())))
    print(seed,counts,flush=True)
    atomic(OUT/f'{seed}-audit.json',json.dumps(counts,indent=2))


if __name__=='__main__':
    for s in SEEDS:
        audit(s)
