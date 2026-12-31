"""E38 timing and yield with no repeated E26 leaves counted as new supply."""
from collections import Counter
import json
import re

from .chars import read
from .control import start,atomic
from .data import sha
from .dev import axiom_ok
from .tau_closure import HERE,get
from .tau_order import DEST,uncomment
from .tau_screen import extract

SCREEN='d4da9326aefdc54462b0ec131bb3838a15e1a97fcc27e4ce06ec6e1f614bb0d6'


def main():
    start()
    alpha=read()
    raw=(HERE/'screen.json').read_bytes()
    if sha(raw)!=SCREEN:
        raise ValueError('manifest changed')
    info=json.loads(raw)
    old=json.loads((DEST/'screen.json').read_text())['rows']
    prior={t for r in old for t in r['statements']}
    leaves={r['path'] for r in old}
    attempts=json.loads((HERE/'all.json').read_text())
    receipts=set()
    names_count=Counter()
    result=Counter()
    for key,order in info['plans'].items():
        first,second=[x for x in attempts if x['key']==key]
        result['reused_leaves']+=int(info['entries'][order[0]]['path'] in leaves)
        names=[name for k in order for name in info['entries'][k]['names']]
        for trial,row in enumerate((first,second),1):
            rec=json.loads((HERE/(row['identity']+'.json')).read_text())
            if not (row['identity'] not in receipts and row['trial']==trial and row['ok'] and
                    {k:v for k,v in rec.items() if k!='log'}==row and row['rc']==0 and
                    Counter(row['reports'])==Counter(names) and all(axiom_ok(rec['log'],n,0) for n in names)):
                raise ValueError('proof receipt disagreement')
            receipts.add(row['identity'])
            result[f'seconds_{trial}']+=rec['seconds']
            result[f'checked_{trial}']+=len(names)
        target=info['entries'][key]
        text=get(target)
        body=extract(text)
        if list(body)!=target['names'] or any(sha(v.encode()) in prior for v in body.values()):
            raise ValueError('prior statement or wrong module')
        code='\n'.join(line.rstrip() for line in uncomment(text).splitlines()
                       if line.strip() and not re.match(r'^(?:(?:public|private) )?(?:import|module)\b',line))
        result.update(modules=1,theorems=len(body),positions=len(alpha.encode(code))+1,chars=len(text))
        names_count.update(body.keys())
    if len(receipts)!=14 or max(names_count.values())!=1:
        raise ValueError('duplicate results')
    atomic(HERE/'yield.json',json.dumps(result,indent=2))
    print(result)


if __name__=='__main__':
    main()
