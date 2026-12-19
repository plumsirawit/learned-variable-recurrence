"""Greedy E15 inference under the shared lock. No training and no retries."""
import json
import os
import sys
import time
import torch

from .bfs_audit import REVISION
from .chars import read
from .control import ROOT,start,atomic
from .gpu_fit import Guard
from .mixed import check_lock,pids
from .novel import V1,OUT,load,sources,key,sha
from .scale_eval import load as model_for
from .supply_generate import step_teacher,student

STUDENTS={'S17':'char-T-10','S29':'seed29-T-10'}


def pass_screen(arm,report):
    r=report['B' if arm=='B' else 'S']
    return (r['eligible']>=50 and r['distinct_targets']>=(20 if arm=='B' else 5)
            and (arm!='B' or r['beyond_fixed']>=10))


def revision(arm):
    if arm=='B':
        return REVISION
    folder=ROOT/STUDENTS[arm]
    data=load(folder/'summary.json')
    if (data['seed']!=int(arm[1:]) or data['contended'] or data['step']!=12000 or data['objective']!='T'
        or data['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())
        or data['data_sha256']!=load(ROOT/'trace_manifest.json',V1)['pairs_sha256']):
        raise ValueError('student mismatch')
    return sha((folder/'last.pt').read_bytes())


@torch.inference_mode()
def run(arm):
    start()
    if not pass_screen(arm,load(ROOT/'supply-report.json')):
        raise SystemExit('screen failed')
    check_lock()
    if pids() or torch.cuda.device_count()!=1:
        raise SystemExit('unavailable')
    guard=Guard(1920)
    torch.cuda.set_per_process_memory_fraction(.72)
    torch.set_float32_matmul_precision('highest')
    rows=sources()
    folder=OUT/arm
    folder.mkdir(exist_ok=True)
    rev=revision(arm)
    begin=time.monotonic()
    if arm=='B':
        actual,generate=step_teacher(guard)
        if actual!=rev:
            raise ValueError('wrong teacher')
    else:
        model=model_for(STUDENTS[arm]).cuda()
        chars=read()
        generate=lambda goals:student(model,chars,guard,goals)
    torch.cuda.synchronize()
    print(arm,'setup',time.monotonic()-begin,flush=True)
    for off in range(0,len(rows),16):
        if guard.stop():
            raise SystemExit('interrupted')
        group=rows[off:off+16]
        keys=[key(pair) for pair in group]
        dest=folder/f'batch-{off}.json'
        if dest.exists():
            obj=load(dest)
            if obj['revision']!=rev or obj['keys']!=keys or len(obj['rows'])!=len(keys):
                raise ValueError('cached batch drift')
            continue
        torch.cuda.reset_peak_memory_stats()
        cpu,t=time.process_time(),time.monotonic()
        out=generate([row['goal'] for i,row in group])
        torch.cuda.synchronize()
        obj=dict(arm=arm,revision=rev,offset=off,keys=keys,gen_s=time.monotonic()-t,
                 cpu_s=time.process_time()-cpu,peak_bytes=torch.cuda.max_memory_allocated(),rows=out)
        if len(out)!=len(keys) or guard.stop() or pids()-{str(os.getpid())}:
            raise SystemExit('stopped or contended')
        atomic(dest,json.dumps(obj))
        if off%512==0:
            print(arm,off,round(time.monotonic()-begin),flush=True)


if __name__=='__main__':
    if sys.argv[1]=='screen':
        start()
        if not pass_screen(sys.argv[2],load(ROOT/'supply-report.json')):
            raise SystemExit(3)
        print(sys.argv[2],revision(sys.argv[2]),len(sources()))
    else:
        run(sys.argv[1].removeprefix('novel-'))
