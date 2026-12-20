"""Controlled E4 GPU turn with overlapping CPU cold checks."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import resource
import sys
import time

from .control import ROOT, start, atomic, blocked, COORD
from .cutoffs import OUT, FOUR, SEEDS, uniform, cohorts, policy, DEPTH, allowance
from .data import sha
from .mixed import check_lock,pids
from .valid import candidate, files
from .valid_sensitivity import REVIEWED
from .verify import check
from . import replay_mixed


def verify(case,item,dest,begin):
    if blocked():
        return
    path=dest/f"{case['name']}.json"
    key=sha(json.dumps([case,item]).encode())
    if path.exists():
        if json.loads(path.read_text())['key']!=key:
            raise ValueError('changed proof')
        return
    from .kimina import VALID
    src=(VALID/(case['name']+'.lean')).read_bytes()
    if sha(src)!=case['sha256']:
        raise ValueError('changed theorem')
    text=src.decode().strip()
    why,proof=candidate(item['text'],text)
    first=check(text,case['name'],proof) if proof else dict(why=why,seconds=0.)
    if blocked():
        return
    again=check(text,case['name'],proof) if first['why']=='verified' else None
    why='replay_failed' if again and again['why']!='verified' else first['why']
    atomic(path,json.dumps(dict(key=key,name=case['name'],why=why,first=first,again=again,
                                elapsed=time.monotonic()-begin)))


def main(job):
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    begin=time.monotonic()
    _,kind,mode=job.split('-')
    if kind not in ('Distill','RL') or mode not in ('restart','continue',*SEEDS):
        raise ValueError('unknown comparison')
    folder,size,count=policy(mode)
    if folder==DEPTH and (not (ROOT/'four-report-4.json').exists() or allowance()<600):
        raise SystemExit('E5 or budget')
    dest=folder/f'{kind}-{mode}'
    dest.mkdir(exist_ok=True,parents=True)
    if (dest/'summary.json').exists():
        raise SystemExit('already finished')
    resumed=(dest/'started').exists()
    atomic(dest/'started',str(time.time()))
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM,StoppingCriteria,StoppingCriteriaList
    from .gpu_fit import Guard
    guard=Guard(min(3120,allowance()) if folder==DEPTH else 3120)
    if torch.cuda.device_count()!=1:
        raise SystemExit('device count')
    torch.cuda.set_per_process_memory_fraction(.75)
    replay_mixed.WORDS.update(REVIEWED.split())
    replay_mixed.PUNCT.update('←⁻')
    tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False,padding_side='left')
    cases=uniform(kind,tok) if mode in SEEDS else cohorts(kind,tok)
    digest=sha(json.dumps(cases).encode())
    if digest!=json.loads(((FOUR if mode in SEEDS else OUT)/'audit.json').read_text())[kind]['digest']:
        raise ValueError('cohort drift')
    cases=cases[:count]
    digest=sha(json.dumps(cases).encode())
    model=AutoModelForCausalLM.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False,
                                               dtype=torch.bfloat16).eval().cuda()
    torch.cuda.synchronize()
    setup=time.monotonic()-begin

    class Stop(StoppingCriteria):
        def __call__(self,input_ids,scores,**kw):
            return torch.full((len(input_ids),),guard.stop(),device=input_ids.device)

    jobs=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for off in range(0,len(cases),size):
            if guard.stop():
                raise SystemExit('interrupted')
            group=cases[off:off+size]
            seed=SEEDS.get(mode,20261224)+off
            batch=dest/f'batch-{off}.json'
            if not batch.exists():
                inp=[c['prompt']+(c['tail'] if mode=='continue' else []) for c in group]
                width=max(map(len,inp))
                x=torch.tensor([[151643]*(width-len(p))+p for p in inp],device='cuda')
                mask=torch.tensor([[0]*(width-len(p))+[1]*len(p) for p in inp],device='cuda')
                torch.manual_seed(seed)
                torch.cuda.reset_peak_memory_stats()
                torch.cuda.synchronize()
                tick=time.monotonic()
                with torch.inference_mode():
                    y=model.generate(input_ids=x,attention_mask=mask,max_new_tokens=4096,
                                     do_sample=True,temperature=.6,top_p=.95,top_k=20,
                                     eos_token_id=[151645,151643],pad_token_id=151643,use_cache=True,
                                     stopping_criteria=StoppingCriteriaList([Stop()]))
                torch.cuda.synchronize()
                seconds=time.monotonic()-tick
                if guard.stop() or pids()-{str(os.getpid())}:
                    raise SystemExit('interrupted or contended')
                results=[]
                for case,seq in zip(group,y[:,width:].tolist(),strict=True):
                    n=next((i+1 for i,v in enumerate(seq) if v in (151645,151643)),None)
                    text=tok.decode(seq[:n],skip_special_tokens=True)
                    if mode=='continue':
                        text=case['text']+text
                    results.append(dict(name=case['name'],tokens=n or len(seq),finish='eos' if n else 'length',
                                        ids=seq[:n],text=text))
                atomic(batch,json.dumps(dict(seed=seed,digest=digest,mode=mode,gen_s=seconds,
                                             peak_bytes=torch.cuda.max_memory_allocated(),
                                             reserved=torch.cuda.max_memory_reserved(),
                                             elapsed=time.monotonic()-begin,rows=results)))
                print(job,off,seconds,sum(r['tokens'] for r in results),flush=True)
            data=json.loads(batch.read_text())
            if data['seed']!=seed or data['digest']!=digest or data['mode']!=mode:
                raise ValueError('stale batch')
            for case,item in zip(group,data['rows'],strict=True):
                if case['name']!=item['name']:
                    raise ValueError('bad pairing')
                jobs.append(pool.submit(verify,case,item,dest,begin))
        for future in jobs:
            future.result()
    if guard.stop() or pids()-{str(os.getpid())} or any(not (dest/(c['name']+'.json')).exists() for c in cases):
        raise SystemExit('incomplete run')
    used=resource.getrusage(resource.RUSAGE_CHILDREN)
    result=dict(setup_s=setup,resumed=resumed,job=job,wall_s=time.monotonic()-begin,
                cpu_s=time.process_time(),lean_cpu_s=used.ru_utime+used.ru_stime,n=len(cases))
    atomic(dest/'summary.json',json.dumps(result,indent=2))
    print(result,flush=True)


if __name__=='__main__':
    main(sys.argv[1])
