"""E14 budget guard and matched-data, matched-6ND and longer fresh fits."""
from dataclasses import replace
import json
import sys
import torch

from .chars import read
from .control import ROOT, COORD, start, atomic, blocked
from .data import sha
from .diversity import population
from .expanded import OUT as V2
from .formal import SIZES
from .gpu_fit import Guard, fit, pack
from .mixed import check_lock, pids

OUT=ROOT/'capacity'
BUDGET_HOURS=28  # Section 0, 20 December 16:15 UTC. Includes all prior charges.
BUDGET_SECONDS=BUDGET_HOURS*3600
ARMS={'reference':('pilot',12000),'large':('large',12000),'compute':('large',3556),
      'more-large':('large',24000),'more-reference':('pilot',24000),
      'v1-large':('large',12000),'v1-reference':('pilot',12000)}
PARAMS={'pilot':11331200,'large':38236160}


def name(arm,seed,rate):
    if arm=='v1-reference':
        return ('char' if seed==17 else 'seed29')+f'-T-{rate}'
    if arm=='reference' and seed==17:
        return f'wide-T-{rate}'
    return f'capacity-{arm}-{seed}-{rate}'


def usage():
    records=[json.loads(line) for line in (COORD/'usage.jsonl').read_text().splitlines()]
    return [r for r in records if r['agent']=='codex' and
            (r['name'] in ('d1-char-wide-T','d1-char-T','d1-e12-repeat','d1-e9-decode') or r['name'].startswith(('d1-e14-','d1-e19-','d1-medium-')))]


def remaining():
    past=usage()
    if not any(r['name']=='d1-char-wide-T' and r['rc']==0 for r in past):
        raise ValueError('reference not completed')
    # Cover rounded usage, interpreter import and teardown, and a final checkpoint.
    return BUDGET_SECONDS-sum(3600*r['gpu_h']+2 for r in past)-120


def expected(lengths,targets,seed,steps):
    ids=torch.randint(len(lengths),(steps,32),generator=torch.Generator().manual_seed(20261211+seed-17))
    lens=lengths[ids]
    return dict(positions=int(lens.amax(1).sum()*32),targets=int(targets[ids].sum()),
                nonpad=int(lens.sum()),unique=int(ids.unique().numel()),draws=ids.numel(),
                draw_sha=sha(ids.numpy().tobytes()),potential_attention=int(lens.amax(1).square().sum()*32))


def preflight(dataset=V2):
    start()
    OUT.mkdir(exist_ok=True)
    from .model import Decoder
    for size,n in PARAMS.items():
        c=replace(SIZES[size],context=512,vocab=read().size)
        model=Decoder(c)
        actual=sum(p.numel() for p in model.parameters())
        if actual!=n:
            raise ValueError('parameter mismatch')
        print(size,actual,model.embed.weight.numel())
        del model
    records=population(dataset)
    lengths=torch.tensor([len(x) for x,y in records])
    targets=torch.tensor([sum(v!=-100 for v in y) for x,y in records])
    info={f'{s}-{n}':expected(lengths,targets,s,n) for s in (17,29) for n in (3556,12000,24000)}
    print(info)
    atomic(OUT/('exposure.json' if dataset==V2 else 'exposure-v1.json'),json.dumps(info,indent=2))


def check_run(arm,seed,rate):
    size,steps=ARMS[arm]
    run=name(arm,seed,rate)
    d=json.loads((ROOT/run/'summary.json').read_text())
    dataset=ROOT if arm.startswith('v1-') else V2
    exposure='exposure-v1.json' if dataset==ROOT else 'exposure.json'
    wanted=json.loads((OUT/exposure).read_text())[f'{seed}-{steps}']
    if (d['contended'] or d['step']!=steps or d['seed']!=seed or d['params']!=PARAMS[size]
        or d['objective']!='T' or d['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())
        or d['data_sha256']!=json.loads((dataset/'data_summary.json').read_text())['pairs_sha256']
        or abs(d['lr']-rate*1e-4)>1e-9 or d['attention_cells']!=wanted['potential_attention']
        or any(d[k]!=wanted[k] for k in ('positions','nonpad','targets'))):
        raise ValueError('training metadata mismatch '+run)
    return d


def plan(stage):
    if stage=='v1':
        return [('v1-large',17,rate) for rate in (3,10)]
    if stage=='v1-paired':
        return [('v1-large',29,json.loads((OUT/'v1-selection.json').read_text())['rate'])]
    if stage in ('large','compute'):
        return [(stage,17,rate) for rate in (3,10)]
    selected=json.loads((OUT/'calibration.json').read_text())
    rates=selected['rates']
    if stage=='alternate-pair':
        if rates!={'reference':10,'large':10,'compute':3}:
            raise ValueError('unexpected primary rates')
        return [(arm,29,13-rates[arm]) for arm in ('reference','large','compute')]
    if stage=='paired':
        return [(arm,29,rates[arm]) for arm in ('reference','large','compute')]
    if stage in ('more-large','more-reference') and selected['extend']:
        return [(stage,17,rates[stage.removeprefix('more-')])]
    raise ValueError('unplanned stage')


def main(stage):
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    seconds=min(3420.,remaining())
    if seconds<180:
        raise SystemExit('budget exhausted')
    guard=Guard(seconds)
    print('guard seconds',seconds,flush=True)
    if torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('require one BF16 GPU')
    torch.cuda.set_per_process_memory_fraction(.7)
    dataset=ROOT if stage.startswith('v1') else V2
    records=population(dataset)
    data,lengths=pack(records)
    packed=data.cuda()
    for arm,seed,rate in plan(stage):
        if guard.stop():
            raise SystemExit('budget or stop')
        size,steps=ARMS[arm]
        c=replace(SIZES[size],context=512,vocab=read().size)
        run=name(arm,seed,rate)
        if not (ROOT/run/'last.pt').exists() and arm=='large' and seed==17 and rate==3:
            fit(c,run,packed,lengths,guard,250,'T',dataset,seed,updates=steps)
        if guard.stop():
            raise SystemExit('budget or stop')
        fit(c,run,packed,lengths,guard,curriculum='T',dataset=dataset,seed=seed,updates=steps)
        if guard.stop():
            raise SystemExit('budget or stop')
        check_run(arm,seed,rate)
        torch.cuda.empty_cache()


if __name__=='__main__':
    if len(sys.argv)==1:
        preflight()
    elif sys.argv[1]=='v1-preflight':
        preflight(ROOT)
    elif sys.argv[1]=='remaining':
        start()
        print(int(remaining()))
    elif sys.argv[1].startswith('capacity-'):
        main(sys.argv[1].removeprefix('capacity-'))
    else:
        raise ValueError('unknown mode')
