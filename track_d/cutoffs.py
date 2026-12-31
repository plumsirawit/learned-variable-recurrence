"""Reconstruct E3 truncated responses from the retained decoded text. No sample selection by proof."""
import json
from collections import Counter

from .control import ROOT, start, atomic
from .valid import files
from .valid_report import attempts
from .kimina import messages
from .data import sha

OUT=ROOT/'cutoffs'
FOUR=ROOT/'valid-four'
DEPTH=ROOT/'depth'
SEEDS={f'draw{k}':20261219+1000*k for k in range(2,33)}


def policy(mode):
    if mode in ('restart','continue'):
        return OUT,16,None
    if mode not in SEEDS:
        raise ValueError('unknown mode')
    n=int(mode[4:])
    if n<=4:
        return FOUR,16,244
    return DEPTH,32,244 if n<=8 else 64


def allowance():
    from .control import COORD
    turns=[r for line in (COORD/'usage.jsonl').read_text().splitlines()
           if (r:=json.loads(line))['agent']=='codex' and r['name'].startswith('d0-depth-')]
    return 9*3600-sum(3600*r['gpu_h']+2 for r in turns)-120


def uniform(kind,tok):
    paths=files()
    rows,_=attempts(paths,kind)
    cases=[]
    for i,p in enumerate(paths):
        if i%16==0:
            batch=json.loads((ROOT/'valid'/f'{kind}-{i}.json').read_text())
        prompt=tok.apply_chat_template(messages(kind,p.read_text()),tokenize=False,add_generation_prompt=True)
        if prompt!=batch['prompts'][i%16]:
            raise ValueError('E3 prompt mismatch')
        cases.append(dict(name=p.stem,sha256=rows[p.stem]['sha256'],
                          prompt=tok(prompt,add_special_tokens=False)['input_ids']))
    return cases


def preflight():
    from transformers import AutoTokenizer
    start()
    FOUR.mkdir(exist_ok=True)
    audit={}
    for kind in ('Distill','RL'):
        tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False)
        cases=uniform(kind,tok)
        audit[kind]=dict(n=len(cases),digest=sha(json.dumps(cases).encode()))
    dest=FOUR/'audit.json'
    if dest.exists() and json.loads(dest.read_text())!=audit:
        raise ValueError('panel drift')
    atomic(dest,json.dumps(audit,indent=2))
    print(audit)


def cohorts(kind,tok):
    paths=files()
    rows,_=attempts(paths,kind)
    eligible=[]
    for p in paths:
        item=rows[p.stem]
        if item['finish']!='length':
            continue
        prompt=tok.apply_chat_template(messages(kind,p.read_text()),tokenize=False,add_generation_prompt=True)
        ids=tok(prompt,add_special_tokens=False)['input_ids']
        text=item['text']
        tail=tok(text,add_special_tokens=False)['input_ids']
        if tok.decode(tail,skip_special_tokens=False)!=text or not tail:
            raise ValueError('cannot reproduce visible prefix')
        eligible.append(dict(name=p.stem,sha256=item['sha256'],prompt=ids,tail=tail,
                             text=text,old_tokens=item['tokens']))
    if len(eligible)!={'Distill':101,'RL':90}[kind]:
        raise ValueError('cohort drift')
    return eligible


def audit():
    from transformers import AutoTokenizer
    start()
    OUT.mkdir(exist_ok=True)
    results={}
    for kind in ('Distill','RL'):
        tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False)
        cohort=cohorts(kind,tok)
        special=set(tok.all_special_ids)
        result=dict(size=len(cohort),token_delta=Counter(len(r['tail'])-r['old_tokens'] for r in cohort),
                    has_replacement=sum('\ufffd' in r['text'] for r in cohort),
                    special_token=sum(bool(special.intersection(r['tail'])) for r in cohort),
                    digest=sha(json.dumps(cohort).encode()))
        results[kind]=result
        print(kind,result)
    atomic(OUT/'audit.json',json.dumps(results,indent=2))


if __name__=='__main__':
    audit()
