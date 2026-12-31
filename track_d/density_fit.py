"""Single-size D1-E19. Each turn has a distinct seed and coordinated GPU ticket."""
import json
import sys
import torch
from .capacity import remaining
from .control import ROOT, start, atomic
from .data import sha
from .density_data import ARMS, OUT, SEEDS, run_name
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .recipe_data import OUT as BASE
from .recipe_fit import train


def inputs(seed,device):
    if seed not in (*SEEDS,41):
        raise ValueError('invalid seed')
    meta = json.loads((OUT/f'{seed}.json').read_text())
    path = OUT/f'{seed}.pt'
    if (meta['seed']!=seed or meta['source']!=json.loads((BASE/'data.json').read_text())['sha256'] or
        meta['sha256']!=sha(path.read_bytes()) or
        meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())):
        raise ValueError('data drift')
    return meta,torch.load(path,map_location=device,weights_only=True)


def new_runs(seed):
    return {a:run_name(seed,a) for a in ARMS if run_name(seed,a).startswith('density-')}


def main(scenario):
    start()
    check_lock()
    if scenario not in ('density-17','density-29') or pids():
        raise SystemExit('unknown or occupied')
    seed = int(scenario.split('-')[1])
    guard = Guard(min(remaining(),1550))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('coordination or GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    meta,bundle = inputs(seed,'cuda')
    for arm,name in new_runs(seed).items():
        if guard.stop():
            raise SystemExit('stopped')
        train('pilot',arm,bundle,meta,guard,seed=seed,run=name)
        torch.cuda.empty_cache()
    atomic(OUT/f'{seed}.done',meta['sha256'])


if __name__=='__main__':
    main(sys.argv[1])
