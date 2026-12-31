"""E46. Frozen development contexts. Reference labels are absent during generation."""
import json
import sys
from .capacity import remaining
from .chars import read as alphabet
from .context_adapt import key,BIND,ARMS,OUT
from .control import ROOT,start,blocked,atomic
from .data import sha
from .decode import main as decode
from .kernel_actions import TRAINING,OUT as SELECTOR
from .local_retrieval import panel,OUT as LOCAL
from .novel import load
from .policy_fit import parent
from .restart_decode import DRAWS
from .restarts import digest
from .visible_names import contexts

PANELS=('main','additional')
FROZEN='7d58d18b0297f1b50ed287a8fbb65a8f55d829580461d8cb59e25c5ed850955a'


def build():
    start()
    a=alphabet()
    models=load(SELECTOR/'training.json',TRAINING)['models']
    inputs={}
    for label in PANELS:
        rows=panel(label)
        sig=digest([digest(r,p) for r,p in rows])
        if len(rows)!=512 or sig!=load(LOCAL/label/'audit-suffix.json')['sites']:
            raise ValueError('changed development panel')
        info=[]
        for r,p in rows:
            if blocked():
                raise SystemExit('paused')
            ctx=contexts(a,r['goal'],r['decl'],r['decl_line'],p,models)['mixed'][0]
            info.append(dict(goal=r['goal'],context=ctx,site=digest(r,p)))
        inputs[label]=info
        print(label,sig,sum(bool(x['context']) for x in info),sum(len(a.encode(x['context'])) for x in info))
    path=OUT/'panels.json'
    body=json.dumps(inputs)
    if path.exists() and path.read_text()!=body:
        raise ValueError('input mismatch')
    atomic(path,body)
    print(sha(body.encode()))


def tag(label,size,seed,arm,j):
    if label not in PANELS or j not in (0,1):
        raise ValueError('invalid panel')
    return f'{label}-{key(size,seed,arm)}-{j}'


def trials(size,seed,j):
    fit=load(OUT/f'contextfit-{size}-{seed}.done')
    if fit['manifest']!=BIND or fit['parent']!=parent(seed,size)[1]:
        raise ValueError('bad parent')
    plans=[]
    for arm in ARMS:
        run=key(size,seed,arm)
        if fit['checkpoints'][arm]!=sha((ROOT/run/'last.pt').read_bytes()):
            raise ValueError('bad weights')
        for label in PANELS:
            plans.append((tag(label,size,seed,arm,j),run,DRAWS[j]))
    return plans


def support():
    return load(OUT/'panels.json',FROZEN),list(map(str,range(512)))


def view(name,inputs):
    label,_,size,seed,arm,j=name.split('-')
    if name!=tag(label,size,int(seed),arm,int(j)):
        raise ValueError('malformed tag')
    return {str(i):(dict(goal=(item['context'] if arm=='L' else '')+item['goal']),'')
            for i,item in enumerate(inputs[label])}


def sample(job):
    start()
    _,size,s,j=job.split('-')
    if remaining()<550:
        raise SystemExit('insufficient time')
    plans=trials(size,int(s),int(j))
    decode(plans,budget=min(remaining(),480),support_fn=support,output=OUT,view=view)
    atomic(OUT/f'{job}.done',json.dumps(plans))


if __name__=='__main__':
    if sys.argv[1]=='build':
        build()
    else:
        sample(sys.argv[1])
