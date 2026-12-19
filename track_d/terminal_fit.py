"""Paired continued imitation with verified or composition-matched first actions."""
from collections import defaultdict
from dataclasses import replace
import json
import random
import torch

from .chars import read
from .cleanup import allowed
from .control import ROOT, start, blocked, atomic
from .data import sha
from .expanded import OUT as V2
from .formal import SIZES
from .gpu_fit import Guard, fit, pack
from .mixed import check_lock,pids
from .terminal import OUT


def build():
    summary=json.loads((OUT/'summary.json').read_text())
    source=(OUT/'sources.json').read_bytes()
    wins=(OUT/'wins.json').read_bytes()
    raw=(V2/'pairs.json').read_bytes()
    if (sha(source)!=summary['manifest'] or sha(wins)!=summary['wins_sha256']
            or sha(raw)!=json.loads((V2/'data_summary.json').read_text())['pairs_sha256']):
        raise ValueError('source drift')
    rows=json.loads(source)
    alphabet=read()
    index={}
    records=[]
    for i,(goal,act) in enumerate(json.loads(raw)):
        if i%4096==0 and blocked():
            raise SystemExit('blocked')
        item=alphabet.example(goal,act)
        if item:
            index[goal,act]=len(records)
            records.append(item)
    success=set(json.loads(wins))
    bins=defaultdict(list)
    positive=defaultdict(list)
    for i,r in enumerate(rows):
        if i%1024==0 and blocked():
            raise SystemExit('blocked')
        action=r['action']
        pair=(r['goal'],action)
        if pair not in index or not allowed(action,r['decl']):
            if i in success:
                raise ValueError('invalid positive')
            continue
        tag=(action.split()[0],len(alphabet.encode(action))//16)
        bins[tag].append(index[pair])
        if i in success:
            rec=json.loads((OUT/f'{i}.json').read_text())
            if (rec['key']!=sha(json.dumps(r).encode()) or rec['why']!='verified' or
                    rec['first']['why']!='verified' or rec['again']['why']!='verified'):
                raise ValueError('uncertified')
            positive[tag].append(index[pair])
    rng=random.Random(20261219)
    matched=[]
    verified=[]
    for tag,ids in sorted(positive.items()):
        verified.extend(ids)
        matched.extend(rng.sample(bins[tag],len(ids)))
    if (len(set(verified))!=3880 or len(set(matched))!=3880 or
            len(records)!=223421 or len(success)!=3880):
        raise ValueError('pool drift')
    return records,matched,verified


def schedules(n,matched,verified,seed):
    draw=torch.Generator().manual_seed(20261219+seed)
    base=torch.randint(n,(2000,32),generator=draw)
    subs=torch.randint(len(matched),(2000,8),generator=draw)
    ans={'A':base}
    for key,pool in [('M',matched),('V',verified)]:
        ids=base.clone()
        ids[:,24:]=torch.tensor(pool)[subs]
        ans[key]=ids
    return ans


def describe():
    start()
    records,m,v=build()
    lengths=torch.tensor([len(x) for x,y in records])
    target=torch.tensor([sum(z!=-100 for z in y) for x,y in records])
    info={'overlap':len(set(m)&set(v)),'schedules':{}}
    for seed in (17,29):
        for arm,ids in schedules(len(records),m,v,seed).items():
            info['schedules'][f'terminal-{arm}-{seed}']=dict(
                schedule=sha(ids.numpy().tobytes()),nonpad=int(lengths[ids].sum()),
                targets=int(target[ids].sum()),positions=int(lengths[ids].amax(1).sum()*32),
                unique=int(ids.unique().numel()))
    atomic(OUT/'draws.json',json.dumps(info,indent=2))
    print(info)


def train():
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    guard=Guard(1500)
    if torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('require one BF16 GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    records,m,v=build()
    data,lengths=pack(records)
    packed=data.cuda()
    cfg=replace(SIZES['pilot'],context=512,vocab=read().size)
    preflight=json.loads((OUT/'draws.json').read_text())
    for seed,base in [(17,'char-T-10'),(29,'seed29-T-10')]:
        parent=ROOT/base/'last.pt'
        for arm,ids in schedules(len(records),m,v,seed).items():
            name=f'terminal-{arm}-{seed}'
            expected=preflight['schedules'][name]
            if guard.stop() or sha(ids.numpy().tobytes())!=expected['schedule']:
                raise SystemExit('paused or schedule changed')
            fit(cfg,name,packed,lengths,guard,curriculum='T',dataset=V2,seed=seed,
                continuation=(parent,ids,arm))
            if guard.stop():
                raise SystemExit('paused')
            result=json.loads((ROOT/name/'summary.json').read_text())
            if result['contended'] or any(result[k]!=val for k,val in expected.items() if k!='unique'):
                raise ValueError('exposure mismatch')
            torch.cuda.empty_cache()


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['terminal']:
        train()
    elif len(sys.argv)==1:
        describe()
    else:
        raise ValueError('unexpected mode')
