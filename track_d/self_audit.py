"""Sensitivity readout for declaration tokens even inside punctuation."""
import json
import sys
from .capacity_panel import PANEL, roots
from .capacity_report import read, phase, extract, summarize
from .control import start, blocked
from .transition import mentions
from .data import sha


def report(tags):
    sites = roots()
    if read(PANEL/'sites.json')!=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                 for r,p in sites]:
        raise ValueError('changed sites')
    result = {}
    for tag in tags:
        if blocked():
            raise SystemExit('stopped')
        _,records = phase(tag)
        for arm in records[0]['slots']:
            actions = extract(records,arm)
            _,e = summarize(actions)
            denied = sorted(i for i in e['combined'] if mentions(sites[i][0]['decl'],actions[i]['tac']))
            result[tag+'/'+arm] = dict(original=len(e['combined']),flagged=denied,
                                        strict=len(e['combined'])-len(denied))
    return result


if __name__=='__main__':
    start()
    print(json.dumps(report(sys.argv[1:])))
