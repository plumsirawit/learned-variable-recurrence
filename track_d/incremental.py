"""D1-E4: eight additional action slots after cheap automation."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import heapq
import json
import re
import resource
import time

import torch
from .control import ROOT, atomic, blocked, start
from .data import sha
from .dev import BAD, SAFE, panel, certify
from .metrics import read
from .model import Config, Decoder
from .train import END, SEP

OUT = ROOT/'incremental'
FIXED = ['simp','rfl','omega','linarith','ring','fun_prop','positivity','norm_num']
STAGES = ['base','fixed','lexical','H','M','S']


def index(dataset=ROOT):
    raw = (dataset/'pairs.json').read_bytes()
    if sha(raw) != json.loads((dataset/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('training corpus changed')
    def words(s):
        return set(re.findall(r"[\w'.]+|[^\s\w]",s))
    postings = defaultdict(list)
    docs = []
    for g,t in json.loads(raw):
        if not SAFE.fullmatch(t) or BAD.search(t) or t in ('aesop','grind'):
            continue
        bag = words(g)
        for w in bag:
            postings[w].append(len(docs))
        docs.append((len(bag), t))

    def retrieve(row, i):
        bag = words(row['goal'])
        common = Counter(j for w in bag for j in postings.get(w,()))
        scores = {}
        for j,n in common.items():
            size,t = docs[j]
            scores[t] = max(scores.get(t,0.), n/(size+len(bag)-n))
        result = heapq.nsmallest(8,scores,key=lambda t:(-scores[t],t))
        return [(t,0) for t in result+['']*(8-len(result))]
    return retrieve


def sampler(arm):
    z = torch.load(ROOT/f'cont-{arm}-17'/'last.pt',weights_only=True)
    if z['stats']['step']!=500 or z['spec']['arm']!=arm or z['spec']['seed']!=17:
        raise ValueError(arm)
    model = Decoder(Config(**z['spec']['config']))
    model.load_state_dict(z['model'])
    model.eval()

    @torch.inference_mode()
    def sample(row,i):
        g = torch.Generator().manual_seed(20261219+i)
        prefix = list(row['goal'].encode()[-192:])+[SEP]
        x = torch.tensor([prefix]*8)
        result = [None]*8
        for step in range(64):
            probs = torch.softmax(model(x,last=True)/.8,-1)
            y = torch.multinomial(probs,1,generator=g)
            for k,t in enumerate(y.flatten().tolist()):
                if result[k] is None and t>=256:
                    txt = bytes(x[k,len(prefix):].tolist()).decode(errors='replace') if t==END else ''
                    result[k] = (txt,step+1)
            if all(result):
                break
            x = torch.cat((x,y),1)
        return [r or ('',64) for r in result]
    return sample


def stage(arm, rows, selected, propose_fn=None, slots=None, verifier=certify):
    start_time = time.monotonic()
    proc = time.process_time()
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    dest = OUT/arm
    dest.mkdir(exist_ok=True)
    if (dest/'summary.json').exists():
        return json.loads((dest/'summary.json').read_text())
    if propose_fn is not None:
        propose = propose_fn
    elif arm in ('base','fixed'):
        propose = lambda row,i:[(t,0) for t in (['aesop','grind'] if arm=='base' else FIXED)]
    elif arm=='lexical':
        propose = index()
    else:
        propose = sampler(arm)
    prepared = []
    for i in selected:
        if blocked():
            raise SystemExit('paused')
        row,prefix = rows[i]
        key = sha(json.dumps([arm,row,prefix]).encode())
        path = dest/f'proposal-{i}.json'
        if not path.exists():
            t = time.monotonic()
            attempts = propose(row,i)
            atomic(path,json.dumps(dict(actions=attempts,gen_s=time.monotonic()-t,key=key)))
        info = json.loads(path.read_text())
        if info['key']!=key or len(info['actions'])!=(slots or (2 if arm=='base' else 8)):
            raise ValueError('proposal drift')
        prepared.append((i,info))

    def check(job):
        i,j,t,key = job
        if blocked():
            return
        path = dest/f'check-{i}-{j}.json'
        if not path.exists():
            row,prefix = rows[i]
            atomic(path,json.dumps(dict(verifier(prefix,row['decl'],t),key=key,action=t)))
        result = json.loads(path.read_text())
        if result['key']!=key or result['action']!=t:
            raise ValueError('verification drift')
        return i,result

    jobs = [(i,j,t,info['key']) for i,info in prepared for j,(t,_) in enumerate(info['actions'])]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(check,jobs))
    if None in results:
        raise SystemExit('paused')
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = time.process_time()-proc + used.ru_utime+used.ru_stime-children.ru_utime-children.ru_stime
    s = dict(arm=arm,panel=len(rows),eligible=len(selected),slots=len(jobs),
             unique=sum(len(set(t for t,_ in r['actions'] if t)) for _,r in prepared),
             solved=sorted({i for i,r in results if r['why']=='verified'}),
             status=Counter(r['why'] for _,r in results),wall_s=time.monotonic()-start_time,cpu_s=cpu,
             gen_s=sum(r['gen_s'] for _,r in prepared),tokens=sum(n for _,r in prepared for _,n in r['actions']),
             verify_s=sum(r['seconds'] for _,r in results))
    atomic(dest/'summary.json',json.dumps(s))
    print(s,flush=True)
    return s


def main():
    start()
    OUT.mkdir(exist_ok=True)
    all_rows = panel(288)
    previous,_ = read('controls')
    if [r['sha256'] for r in previous]!=[sha(p.encode()) for _,p in all_rows[:96]]:
        raise ValueError('previous panel drift')
    rows = all_rows[96:]
    if len({(r['file'],r['decl_line']) for r,p in all_rows})!=288:
        raise ValueError('duplicates')
    selected = list(range(len(rows)))
    summaries = {}
    for arm in STAGES:
        summaries[arm] = stage(arm,rows,selected)
        if arm=='base':
            selected = sorted(set(selected)-set(summaries[arm]['solved']))
    atomic(OUT/'summary.json',json.dumps(summaries,indent=2))


if __name__=='__main__':
    main()
