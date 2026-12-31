"""Counterfactual sensitivity only. Never grant model credit for rewritten output."""
import json
import re
from .capacity_panel import cold, roots
from .capacity_report import phase, extract
from .control import ROOT, start, blocked, atomic
from .data import sha
from .self_audit import report
from .transition import mentions

TAGS=('primary','paired','more','v1','v1-paired','alternate','alternate-pair',
      'recipe-pilot','recipe-large','recipe-pilot-stage1','recipe-large-stage1')
DEST=ROOT/'sensitivity'


def omit(text,name):
    m=re.fullmatch(r'(simp(?: only)?) \[([^\[\]]+)\]',text)
    if not m:
        raise ValueError('unknown action')
    parts=[s.strip() for s in m[2].split(',') if not mentions(name,s)]
    if not parts:
        raise ValueError('empty list')
    new=m[1]+' ['+', '.join(parts)+']'
    if new==text or mentions(name,new):
        raise ValueError('name retained')
    return new


def main():
    start()
    DEST.mkdir(exist_ok=True)
    rows=roots()
    summary=report(TAGS)
    results=[]
    for k,r in summary.items():
        if not r['flagged']:
            continue
        tag,arm=k.split('/')
        _,records=phase(tag)
        actions=extract(records,arm)
        for i in r['flagged']:
            if blocked():
                raise SystemExit('paused')
            row,prefix=rows[i]
            original=actions[i]
            text=omit(original['tac'],row['decl'])
            post=original.get('post',{}).get('verified',False)
            key=sha(json.dumps([prefix,row['decl'],text,post]).encode())
            path=DEST/(key+'.json')
            if not path.exists():
                atomic(path,json.dumps(dict(key=key,outcome=cold(prefix,row['decl'],text,post))))
            receipt=json.loads(path.read_text())
            if receipt['key']!=key:
                raise ValueError('stale')
            results.append(dict(tag=tag,arm=arm,site=i,post=post,verified=receipt['outcome']['verified'],key=key))
            print(tag,arm,i,post,results[-1]['verified'],flush=True)
    atomic(DEST/'summary.json',json.dumps(dict(summary=summary,stripped=results),indent=2))


if __name__=='__main__':
    main()
