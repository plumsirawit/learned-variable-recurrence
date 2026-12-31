"""E19. Paired action, goal, source, sparse-label and repetition schedules."""
import json
import os
import torch
from .control import ROOT, atomic, blocked, start
from .data import sha
from .recipe_data import BATCH, OUT as BASE, PHASE, STEPS, audit
from .train import END, PAD

OUT = ROOT/'density'
ARMS = ('T','C','G','S','R','H')
SEEDS = (17,29)


def run_name(seed, arm):
    if seed == 17 and arm in ('T','C'):
        return f'recipe-pilot-{arm}'
    return f'density-{seed}-{arm}'


def dense(rows):
    extra = rows.clone()
    x, y = extra.unbind(1)
    following = torch.roll(x, -1, dims=1)
    fill = y.eq(-100) & x.ne(PAD)
    if fill[:,-1].any() or following[fill].eq(PAD).any():
        raise ValueError('missing action label')
    y[fill] = following[fill]
    return extra


def packed(actions, n, gen):
    # One END boundary per row. Predict the next goal after the boundary.
    width = actions.size(2)
    order = torch.randperm(len(actions), generator=gen)
    lens = actions[:,0].ne(PAD).sum(1)+1
    required = width*n+1
    cut = int(torch.searchsorted(lens[order].cumsum(0),required))+1
    if cut>len(actions):
        raise ValueError('insufficient positions')
    x = actions[order[:cut],0]
    rows = torch.full((len(x),width+1), PAD, dtype=x.dtype)
    rows[:,:-1] = x
    rows.scatter_(1,(lens[order[:cut]]-1)[:,None],END)
    blocks = rows[rows.ne(PAD)][:required].unfold(0,width+1,width)
    return torch.stack([blocks[:,:-1],blocks[:,1:]],1), order[:cut]


def sparse(blocks, counts, gen):
    masked = blocks.clone()
    batch = len(blocks)//len(counts)
    if batch*len(counts)!=len(blocks) or masked[:,1].eq(-100).any():
        raise ValueError('invalid source')
    for j, count in enumerate(counts.tolist()):
        if j%64==0 and blocked():
            raise SystemExit('stopped')
        y = masked[j*batch:(j+1)*batch,1]
        if not 0<count<=y.numel():
            raise ValueError('invalid target count')
        indices = torch.randperm(y.numel(), generator=gen)[count:]
        y[indices//y.size(1),indices%y.size(1)] = -100
    return masked


def stream(n, total, gen):
    return torch.cat([torch.randperm(n,generator=gen)
                      for _ in range((total+n-1)//n)])[:total]


def prepare(seed):
    start()
    if seed not in (*SEEDS,41):
        raise ValueError('unknown seed')
    OUT.mkdir(exist_ok=True)
    file = OUT/f'{seed}.pt'
    if file.exists():
        raise ValueError('preserve existing data')
    info = json.loads((BASE/'data.json').read_text())
    if sha((BASE/'data.pt').read_bytes())!=info['sha256']:
        raise ValueError('E17 drift')
    src = torch.load(BASE/'data.pt', map_location='cpu', weights_only=True)
    size = info['sizes']
    n, blocks = size['action'], size['lang']
    total = PHASE*BATCH
    gen = torch.Generator().manual_seed(20261220+seed)
    if seed==17:
        t, c = (src['draws'][a].clone() for a in ('T','C'))
        panels = src['panels']
    else:
        t = torch.randint(n,(STEPS,BATCH),generator=gen)
        c = t.clone()
        c[:PHASE] = len(src['data'])-blocks+stream(blocks,total,gen).view(PHASE,BATCH)
        uniq = t[PHASE:].unique()
        panel = uniq[torch.randperm(len(uniq),generator=gen)[:256]]
        panels = dict(train=src['data'][panel],cal=src['panels']['cal'])
    data = src['data']
    action = data[:n]
    pool = [data]
    ids = {'T':t,'C':c}
    def add(arm, rows, index):
        ids[arm] = t.clone()
        ids[arm][:PHASE] = sum(map(len,pool))+index.view(PHASE,BATCH)
        pool.append(rows)
    # G and S are materialized in draw order, with a separate schedule audit below.
    trows = action[t[:PHASE].flatten()]
    counts = trows[:,1].ne(-100).view(PHASE,-1).sum(1)
    add('G',dense(trows),torch.arange(total))
    add('S',sparse(data[c[:PHASE].flatten()],counts,gen),torch.arange(total))
    quarter = torch.randperm(blocks,generator=gen)[:blocks//4] + len(data)-blocks
    ids['R'] = t.clone()
    ids['R'][:PHASE] = quarter[stream(len(quarter),total,gen)].view(PHASE,BATCH)
    h, source = packed(action,blocks,gen)
    add('H',h,c[:PHASE]-len(data)+blocks)
    joined = torch.cat(pool)
    draws = {a:[audit(joined,i[:PHASE]),audit(joined,i[PHASE:])] for a,i in ids.items()}
    for a, parent in [('G','T'),('S','C')]:
        draws[a][0]['unique'] = draws[parent][0]['unique']
        draws[a][0]['source_schedule'] = draws[parent][0]['schedule']
    if (draws['S'][0]['targets']!=draws['T'][0]['targets'] or
        draws['G'][0]['targets']!=draws['T'][0]['nonpad'] or
        len({x[0]['targets'] for a,x in draws.items() if a in 'CRH'})!=1 or
        any(x[1]!=draws['T'][1] for x in draws.values()) or
        (seed==17 and any(info['draws'][k]!=draws[k] for k in 'TC'))):
        raise ValueError('exposure mismatch')
    if blocked():
        raise SystemExit('stopped')
    tmp = file.with_suffix('.tmp')
    torch.save(dict(data=joined,draws=ids,panels=panels,h_rows=source),tmp)
    os.replace(tmp,file)
    meta = dict(seed=seed,draws=draws,source=info['sha256'],alphabet=info['alphabet'],
                sha256=sha(file.read_bytes()),h_rows=len(source),
                h_draws=sha(source.numpy().tobytes()))
    atomic(file.with_suffix('.json'),json.dumps(meta,indent=2))
    print(seed,meta['sha256'],len(source),[(a,d[0]['unique'],d[0]['targets']) for a,d in draws.items()])


if __name__=='__main__':
    for seed in SEEDS:
        prepare(seed)
