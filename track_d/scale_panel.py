"""Frozen validation support for D1-E5. Share the exact verifier calls across orderings."""
from . import incremental as inc
from .control import ROOT, start, atomic
from .dev import panel
from .data import sha
import json

OUT = ROOT/'scale-panel'


def roots():
    rows = panel(1312)
    if len({(r['file'],r['decl_line']) for r,p in rows}) != len(rows):
        raise ValueError('duplicate site')
    for i,(_,prefix) in enumerate(rows[96:288]):
        prev = inc.ROOT/'incremental/base'/f'proposal-{i}.json'
        if json.loads(prev.read_text())['key']!=sha(json.dumps(['base',rows[i+96][0],prefix]).encode()):
            raise ValueError('dev drift')
    return rows[800:]


def main():
    start()
    inc.OUT = OUT
    OUT.mkdir(exist_ok=True)
    rows = roots()
    selected = list(range(len(rows)))
    base = inc.stage('base',rows,selected)
    selected = sorted(set(selected)-set(base['solved']))
    lexical = inc.stage('lexical',rows,selected)
    atomic(OUT/'summary.json',json.dumps(dict(base=base,lexical=lexical)))


if __name__=='__main__':
    main()
