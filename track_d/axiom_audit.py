"""Retrospective text-only audit, no proof credit or change to frozen protocols."""
from collections import Counter
import json
import re
from .control import ROOT,start,blocked,atomic


def scan(path):
    stats=Counter()
    for file in path.glob('*.json'):
        if blocked():
            raise SystemExit('stopped')
        if not file.stem.isdigit() and file.parent.name not in ('checks',):
            continue
        raw=file.read_text()
        stats['files']+=1
        stats['uncertified']+=int('uncertified' in raw)
        if re.search(r'depends on axioms: \[[^\]]*(?<![.\w])choice\b',raw):
            stats['short_name']+=1
            stats['short_uncertified']+=int('uncertified' in raw)
    return stats


if __name__=='__main__':
    start()
    paths=['capacity/panel/'+t for t in ('controls','primary','paired','more','alternate','alternate-pair','v1','v1-paired')]
    paths+=['terminal','novel/checks','diversity/checks']
    result={p:scan(ROOT/p) for p in paths}
    print(result)
    atomic(ROOT/'axiom-audit.json',json.dumps(result,indent=2))
