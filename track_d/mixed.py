"""D0-E1 locked single-process GPU inference on miniF2F Valid."""
import json
import os
import subprocess
import time
from pathlib import Path

from .control import ROOT, COORD, blocked, start, atomic
from .data import sha
from .fetch import REVS
from .kimina import VALID, messages, panel

SCENARIOS = {'mixed': (4096,17,2100), 'extra': (4096,1017,2100), 'long': (8096,17,3300)}


def manifest():
    files = sorted(set(VALID.glob('*.lean'))-set(panel()),key=lambda p:sha(p.name.encode()))[:16]
    if len(files) != 16:
        raise ValueError('missing panel')
    for p in files:
        messages('RL',p.read_text())
    return files


def check_lock():
    if not (COORD/'READY').exists() or (COORD/'PAUSE_GPU').exists():
        raise SystemExit('coordination unavailable')
    lock = COORD/'gpu.lock'
    if not any(p.is_symlink() and p.readlink() == lock for p in Path('/proc/self/fd').iterdir()):
        raise SystemExit('no inherited coordination descriptor')
    for _ in range(20):
        holder = json.loads((COORD/'owner.json').read_text())
        if holder.get('agent') == 'codex' and holder.get('child_pid') == os.getpid():
            return
        time.sleep(.1)
    raise SystemExit('wrong holder')


def pids():
    return set(subprocess.check_output(['nvidia-smi','--query-compute-apps=pid',
                                       '--format=csv,noheader,nounits'],text=True,timeout=5).split())


def main(scenario):
    full = scenario in ('valid-Distill','valid-RL')
    cap, seed, limit = (4096,20261219,3200) if full else SCENARIOS[scenario]
    repeats, width = (1,16) if full else (4,4)
    start()
    check_lock()
    if pids():
        raise SystemExit('existing CUDA workload')
    t0 = time.monotonic()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList
    if torch.cuda.device_count()!=1:
        raise SystemExit('unexpected device count')
    torch.cuda.set_per_process_memory_fraction(.65)

    class Guard(StoppingCriteria):
        last = 0.
        reason = None

        def stop(self):
            now = time.monotonic()
            if now-self.last > 5:
                self.last = now
                if blocked() or (COORD/'PAUSE_GPU').exists() or now-t0 > limit:
                    self.reason = 'interrupted'
                elif pids()-{str(os.getpid())}:
                    self.reason = 'contention'
            return bool(self.reason)

        def __call__(self, input_ids, scores, **kw):
            return torch.full((len(input_ids),),self.stop(),device=input_ids.device)

    guard = Guard()
    if full:
        from .valid import files as valid_files
        files = valid_files()
    else:
        files = manifest()
    out = ROOT/('valid' if full else scenario)
    out.mkdir(exist_ok=True)
    for kind, rev in REVS.items():
        if full and scenario!='valid-'+kind:
            continue
        if guard.stop():
            break
        load = time.monotonic()
        tok = AutoTokenizer.from_pretrained(ROOT/kind,padding_side='left',trust_remote_code=False)
        model = AutoModelForCausalLM.from_pretrained(ROOT/kind,dtype=torch.bfloat16,
                                                     trust_remote_code=False).eval().cuda()
        torch.cuda.synchronize()
        print(kind, 'setup',time.monotonic()-load,flush=True)
        for index in range(0,len(files),width):
            dest = out/f'{kind}-{index}.json'
            if dest.exists():
                continue
            if guard.stop():
                break
            batch = files[index:index+width]
            prompts = [tok.apply_chat_template(messages(kind,p.read_text()), tokenize=False,
                                                add_generation_prompt=True) for p in batch]
            x = tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False).to('cuda')
            eos = [151645,151643]
            torch.manual_seed(seed+index)
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
            t = time.monotonic()
            with torch.inference_mode():
                y = model.generate(**x,max_new_tokens=cap,temperature=.6,top_p=.95,top_k=20,
                                   num_return_sequences=repeats,do_sample=True,use_cache=True,
                                   eos_token_id=eos,pad_token_id=eos[1],
                                   stopping_criteria=StoppingCriteriaList([guard]))
            torch.cuda.synchronize()
            elapsed = time.monotonic()-t
            guard.last = 0
            guard.stop()
            rows = []
            for j, ids in enumerate(y[:,x.input_ids.size(1):].tolist()):
                p = batch[j//repeats]
                end = next((i+1 for i,v in enumerate(ids) if v in eos),None)
                rows.append(dict(name=p.stem, sha256=sha(p.read_bytes()), k=j%repeats+1, tokens=len(ids[:end]),
                                 finish='eos' if end else guard.reason or 'length',
                                 text=tok.decode(ids[:end],skip_special_tokens=True)))
            result = dict(revision=rev,cap=cap,seed=seed+index, gen_s=elapsed, peak_bytes=torch.cuda.max_memory_allocated(),
                          reserved_bytes=torch.cuda.max_memory_reserved(), cpu_s=time.process_time(),
                          rows=rows, prompts=prompts, interrupted=guard.reason)
            atomic(dest if not guard.reason else dest.with_suffix('.partial'),json.dumps(result))
            print(kind,index,elapsed,sum(r['tokens'] for r in rows),guard.reason,flush=True)
        del model
        torch.cuda.empty_cache()


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv)>1 else "mixed")
