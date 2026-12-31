"""Validate all retained tail IDs, timestamps, primary labels and cold replays."""
from collections import Counter
import json
from .control import ROOT, start
from .cutoffs import OUT, FOUR, SEEDS, cohorts, policy
from .data import sha
from .metrics import paired
from .valid import files,FIXED


def solved(kind):
    wins=set()
    for p in files():
        for action in FIXED if kind=='symbolic' else [kind]:
            name=f'{p.stem}-{action}.json'
            rec=json.loads((ROOT/f'valid-checks/{kind}'/name).read_text())
            if rec['why']=='unsupported':
                rec=json.loads((ROOT/'valid-secondary'/name).read_text())
            if rec['why']=='verified':
                if rec['again']['why']!='verified':
                    raise ValueError('unreplayed')
                wins.add(p.stem)
    return wins


def arm(kind,mode,cases,tok):
    folder,size,count=policy(mode)
    dest=folder/f'{kind}-{mode}'
    cases=cases[:count]
    meta=json.loads((dest/'summary.json').read_text())
    if meta['job']!=f'cutoff-{kind}-{mode}' or meta['n']!=len(cases):
        raise ValueError('wrong comparison')
    digest=sha(json.dumps(cases).encode())
    stats=Counter()
    costs=Counter()
    markers={}
    peak=0
    for off in range(0,len(cases),size):
        batch=json.loads((dest/f'batch-{off}.json').read_text())
        if batch['digest']!=digest or batch['seed']!=SEEDS.get(mode,20261224)+off or batch['mode']!=mode:
            raise ValueError('stale generation')
        costs['gen_s']+=batch['gen_s']
        peak=max(peak,batch['peak_bytes'])
        for case,row in zip(cases[off:off+size],batch['rows'],strict=True):
            p=case['name']
            ids=row['ids']
            text=tok.decode(ids,skip_special_tokens=True)
            if mode=='continue':
                text=case['text']+text
            ended=ids[-1] in (151643,151645)
            if (row['name']!=p or row['text']!=text or len(ids)!=row['tokens'] or
                    len(ids)>4096 or (not ended and len(ids)!=4096) or ended!=(row['finish']=='eos')):
                raise ValueError('invalid sampled output')
            result=json.loads((dest/f'{p}.json').read_text())
            if result['key']!=sha(json.dumps([case,row]).encode()):
                raise ValueError('verification input drift')
            if not meta['resumed'] and not batch['elapsed']<=result['elapsed']<=meta['wall_s']:
                raise ValueError('clock mismatch')
            costs['tokens']+=len(ids)
            costs['check_s']+=result['first']['seconds']
            if result['again']:
                costs['replay_s']+=result['again']['seconds']
            stats[result['why']]+=1
            if result['why']=='verified':
                if result['again']['why']!='verified' or result['first']['why']!='verified':
                    raise ValueError('unreplayed output')
                markers[p]=result['elapsed']
    return dict(**meta,**costs,peak_bytes=peak,counts=stats),markers


def compare(kind):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False)
    cases=cohorts(kind,tok)
    stable={r['name'] for r in cases if len(r['tail'])==r['old_tokens']}
    auto=solved('symbolic')
    initial=solved(kind)
    reports={}
    times={}
    for mode in ('restart','continue'):
        reports[mode],times[mode]=arm(kind,mode,cases,tok)
    cuts=[None] if any(r['resumed'] for r in reports.values()) else [600,900,None]
    budgets={}
    for cutoff in cuts:
        wins={k:{p for p,v in attempts.items() if cutoff is None or v<=cutoff} for k,attempts in times.items()}
        if any(roots&initial for roots in wins.values()):
            raise ValueError('unexpected overlap')
        a,b=wins['continue'],wins['restart']
        budgets[str(cutoff or 'full')]=dict(counts={m:len(w) for m,w in wins.items()},
               extra_vs_symbolic={m:len(w-auto) for m,w in wins.items()},
               total_valid={m:len(initial|w) for m,w in wins.items()},paired=paired(a,b),
               stable_token_count_only=paired(a&stable,b&stable))
    return dict(initial=len(initial),n=len(cases),arms=reports,budgets=budgets)


if __name__=='__main__':
    start()
    print(json.dumps({m:compare(m) for m in ('Distill','RL')},indent=2))
