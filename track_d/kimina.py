"""Local development inference. Never read a locked split."""
import hashlib
import json
import re
import sys
import time
from .control import ROOT, SHARED, atomic, blocked, start
from .fetch import REVS

VALID = SHARED / 'minif2f_src/miniF2F-lean4/MiniF2F/Valid'
SYSTEM = {'Distill': 'You are an expert in mathematics and Lean 4.',
          'RL': 'You are an expert in mathematics and proving theorems in Lean 4.'}


def panel():
    return sorted(VALID.glob('*.lean'), key=lambda p: (p.stat().st_size, p.name))[:4]


def messages(kind, src, problem=None):
    formal, n = re.subn(r'(:=\s*by)\s+sorry\s*$', r'\1\n', src)
    if n != 1:
        raise ValueError('missing proof slot')
    msg = "Think about and solve the following problem step by step in Lean 4."
    if problem is not None:
        msg += '\n# Problem:' + problem
    msg += '\n# Formal statement:\n```lean4\n' + formal + '\n```\n'
    return [dict(role='system', content=SYSTEM[kind]), dict(role='user', content=msg)]


def run(kind):
    start()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

    class Guard(StoppingCriteria):
        def __call__(self, input_ids, scores, **kw):
            return torch.full((len(input_ids),), blocked(), device=input_ids.device)

    out = ROOT / ('cpu-' + kind + '.json')
    if out.exists():
        raise FileExistsError(out)
    torch.manual_seed(17)
    t = time.monotonic()
    tok = AutoTokenizer.from_pretrained(ROOT / kind, padding_side='left', trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(ROOT / kind, dtype=torch.float32, trust_remote_code=False).eval()
    files = panel()
    prompts = [tok.apply_chat_template(messages(kind, p.read_text()), tokenize=False,
                                       add_generation_prompt=True) for p in files]
    x = tok(prompts, padding=True, return_tensors='pt', add_special_tokens=False)
    t1 = time.monotonic()
    print(kind, 'ready', t1-t, x.input_ids.shape)
    eos = [151645, 151643]
    with torch.inference_mode():
        y = model.generate(**x, max_new_tokens=1024, temperature=.6, top_p=.95, top_k=20,
                           use_cache=True, do_sample=True, eos_token_id=eos, pad_token_id=eos[1],
                           stopping_criteria=StoppingCriteriaList([Guard()]))
    elapsed = time.monotonic()-t1
    rows = []
    for f, prompt, ids in zip(files, prompts, y[:, x.input_ids.size(1):].tolist(), strict=True):
        end = next((i+1 for i,v in enumerate(ids) if v in eos), None)
        rows.append(dict(name=f.stem, prompt=prompt, sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                         tokens=len(ids[:end]), finish='eos' if end else 'interrupted' if blocked() else 'length',
                         text=tok.decode(ids[:end], skip_special_tokens=True)))
    result = dict(revision=REVS[kind], setup_s=t1-t, gen_s=elapsed, cpu_s=time.process_time(), rows=rows)
    atomic(out if not blocked() else out.with_suffix('.partial'), json.dumps(result))
    print(kind, elapsed, [r['tokens'] for r in rows])


if __name__ == '__main__':
    run(sys.argv[1])
