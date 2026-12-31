"""Greedy, train-only BFS and scratch rollout collection under one exclusive ticket."""
import json
import os
import time
import torch

from .bfs_audit import MODEL, verify, REVISION
from .cached import Cache
from .chars import read
from .control import ROOT, start, atomic
from .data import sha
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .scale_eval import load
from .supply import OUT, train_roots
from .train import END, SEP, PAD


def step_teacher(guard):
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList
    if verify()!=json.loads((ROOT/'bfs-verified.json').read_text()):
        raise ValueError('teacher drift')
    tokenizer=AutoTokenizer.from_pretrained(MODEL,local_files_only=True,padding_side='left',trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False,
                                               dtype=torch.bfloat16).eval().cuda()
    if model.config.max_position_embeddings!=4096 or tokenizer.eos_token_id!=151643:
        raise ValueError('teacher config changed')
    tokenizer.pad_token=tokenizer.eos_token

    class Stop(StoppingCriteria):
        def __call__(self,input_ids,scores,**kwargs):
            return torch.full((len(input_ids),),guard.stop(),device=input_ids.device)

    def run(goals):
        prompts=[s+':::' for s in goals]
        tokens=tokenizer(prompts)['input_ids']
        valid=[i for i,p in enumerate(tokens) if len(p)<=4096-128]
        results=[dict(text='',tokens=0,reason='oversized',prompt_tokens=len(p)) for p in tokens]
        if not valid:
            return results
        inputs=tokenizer([prompts[i] for i in valid],padding=True,return_tensors='pt').to('cuda')
        output=model.generate(**inputs,do_sample=False,max_new_tokens=128,use_cache=True,
                              eos_token_id=151643,pad_token_id=151643,
                              stopping_criteria=StoppingCriteriaList([Stop()]))
        for i,seq in zip(valid,output[:,inputs.input_ids.size(1):].tolist(),strict=True):
            end=seq.index(151643) if 151643 in seq else None
            text=tokenizer.decode(seq[:end],skip_special_tokens=False).strip() if end is not None else ''
            results[i]=dict(text=text,tokens=end+1 if end is not None else len(seq),
                            reason='eos' if end is not None else 'length',prompt_tokens=len(tokens[i]))
        return results
    return REVISION,run


def student(model,alphabet,guard,goals):
    device=model.embed.weight.device
    prompts=[alphabet.encode(g)[-384:]+[SEP] for g in goals]
    width=max(map(len,prompts))
    tokens=torch.tensor([p+[PAD]*(width-len(p)) for p in prompts],device=device)
    lengths=torch.tensor(list(map(len,prompts)),device=device)
    c=Cache(model)
    logits=c.forward(tokens,lengths)
    generated=[]
    finished=torch.zeros(len(goals),device=device,dtype=torch.bool)
    for i in range(128):
        if i%8==0 and guard.stop():
            raise SystemExit('stopped')
        nxt=logits.argmax(-1)
        generated.append(nxt)
        finished |= (nxt==PAD)|(nxt==SEP)|(nxt==END)
        if i==127 or (i%8==7 and bool(finished.all())):
            break
        logits=c.forward(nxt[:,None])
    results=[]
    for prompt,seq in zip(prompts,torch.stack(generated,1).tolist(),strict=True):
        text,reason,n='','length',len(seq)
        for j,t in enumerate(seq):
            if t in (END,PAD,SEP):
                reason,n='special',j+1
                if t==END:
                    try:
                        text,reason=alphabet.decode(seq[:j]),'eos'
                    except UnicodeDecodeError:
                        reason='invalid_utf8'
                break
        results.append(dict(text=text,reason=reason,tokens=n,prompt_tokens=len(prompt)))
    return results


@torch.inference_mode()
def run():
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    guard=Guard(3000)
    if torch.cuda.device_count()!=1:
        raise SystemExit('unexpected device count')
    torch.cuda.set_per_process_memory_fraction(.72)
    torch.set_float32_matmul_precision('highest')
    rows=train_roots()
    for arm in ('S','B'):
        if guard.stop():
            raise SystemExit('stopped')
        begin=time.monotonic()
        folder=OUT/arm
        folder.mkdir(exist_ok=True,parents=True)
        if arm=='S':
            ref='char-T-10'
            revision=sha((ROOT/ref/'last.pt').read_bytes())
            model=load(ref).cuda()
            alphabet=read()
            generate=lambda goals:student(model,alphabet,guard,goals)
        else:
            revision,generate=step_teacher(guard)
        torch.cuda.synchronize()
        print(arm,'setup',time.monotonic()-begin,flush=True)
        for i in range(0,len(rows),16):
            group=rows[i:i+16]
            keys=[sha(json.dumps(item).encode()) for item in group]
            dest=folder/f'batch-{i}.json'
            if dest.exists():
                prev=json.loads(dest.read_text())
                if prev['revision']!=revision or [r['key'] for r in prev['rows']]!=keys:
                    raise ValueError('changed batch')
                continue
            if guard.stop():
                raise SystemExit('stopped')
            torch.cuda.reset_peak_memory_stats()
            t=time.monotonic()
            cpu=time.process_time()
            result=generate([r['goal'] for r,prefix in group])
            torch.cuda.synchronize()
            payload=dict(arm=arm,revision=revision,offset=i,gen_s=time.monotonic()-t,
                         cpu_s=time.process_time()-cpu,peak_bytes=torch.cuda.max_memory_allocated(),
                         rows=[dict(r,key=k) for r,k in zip(result,keys,strict=True)])
            if guard.stop() or pids()-{str(os.getpid())}:
                raise SystemExit('stopped or contended')
            atomic(dest,json.dumps(payload))
            print(arm,i,payload['gen_s'],sum(r['tokens'] for r in result),flush=True)
        del generate
        if arm=='S':
            del model
        torch.cuda.empty_cache()


if __name__=='__main__':
    run()
