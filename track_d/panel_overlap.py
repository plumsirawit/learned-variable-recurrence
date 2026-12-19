"""Compare only file and declaration line keys on the science development harness."""
import json
from .capacity_panel import PANEL
from .control import ROOT, SHARED, start
from .dev import panel


def keys(path):
    return {(r['file'],r['decl_line']) for r in map(json.loads,path.read_text().splitlines())}


def main():
    start()
    dev=keys(SHARED/'mathlib_ds/p2_dev800.jsonl')
    folder=SHARED/'runs_p2/dev_hv2/auto_p2C_auto_lr0.0003'
    use=set.union(*(keys(p) for p in folder.glob('results_*.jsonl')))
    if len(dev)!=800 or len(use)!=710 or not use<=dev:
        raise ValueError('unexpected development support')
    main={(r['file'],r['line']) for r in json.loads((PANEL/'sites.json').read_text())}
    rows=panel(1312)
    base=set(json.loads((ROOT/'scale-panel/summary.json').read_text())['base']['solved'])
    residual={(r['file'],r['decl_line']) for i,(r,p) in enumerate(rows[800:]) if i not in base}
    cal={(r['file'],r['decl_line']) for r,p in rows[288:800]}
    for label,group in [('E14',main),('E9',residual),('calibration candidates',cal)]:
        print(label,len(group),len(group&dev),len(group&use),
              len({x[0] for x in group}&{x[0] for x in use}))


if __name__=='__main__':
    main()
