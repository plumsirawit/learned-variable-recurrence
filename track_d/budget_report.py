"""D0 matched caps, per-batch clocks counted once. Development data only."""
import json
import sys
from collections import Counter
from .control import ROOT
from .mixed import manifest
from .data import sha


def results(model,scenarios):
    files = manifest()
    solved = set()
    controls = set()
    for tactic in ('decide','norm_num'):
        controls.update(json.loads((ROOT/'mixed-checks'/f'{tactic}.json').read_text())['solved']['1'])
    batch_time = replay_time = check_time = peak = reserved = tokens = 0
    counts = Counter()
    finishes = Counter()
    first_solved = set()
    for scenario in scenarios:
        for index in range(0,16,4):
            batch = json.loads((ROOT/scenario/f'{model}-{index}.json').read_text())
            if batch['interrupted'] or len(batch['rows'])!=16:
                raise ValueError('incomplete')
            batch_time += batch['gen_s']
            peak = max(peak,batch['peak_bytes'])
            reserved = max(reserved,batch['reserved_bytes'])
            for j,row in enumerate(batch['rows']):
                p = files[index+j//4]
                dest = ROOT/f'replay-{scenario}'/model/f'{p.stem}-{j%4+1}.json'
                result = json.loads(dest.read_text())
                if result['key']!=sha(json.dumps(row).encode()) or sha(p.read_bytes())!=row['sha256']:
                    raise ValueError('mismatch')
                counts[result['why']]+=1
                finishes[row['finish']]+=1
                tokens+=row['tokens']
                check_time+=result['first']['seconds']
                if result['replay']:
                    replay_time+=result['replay']['seconds']
                if result['why']=='verified':
                    if not result['replay'] or result['replay']['why']!='verified':
                        raise ValueError('no replay')
                    solved.add(p.stem)
                    if scenario==scenarios[0] and row['k']==1:
                        first_solved.add(p.stem)
    n=len(solved-controls)
    return dict(model=model,scenarios=scenarios,n=16,k=4*len(scenarios),first=len(first_solved),
                verified=len(solved),solved=sorted(solved),incremental=n,union=len(controls|solved),
                tokens=tokens,tokens_per_problem=tokens/16,gen_s=batch_time,tokens_per_s=tokens/batch_time,
                gpu_generation_s_per_new=batch_time/n if n else None, verify_s=check_time,replay_s=replay_time,
                peak_bytes=peak,peak_reservation_bytes=reserved,attempts=counts,finish=finishes)


if __name__=='__main__':
    print(json.dumps([results(m,sys.argv[1:] or ['mixed']) for m in ('Distill','RL')],indent=2))
