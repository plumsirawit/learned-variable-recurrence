"""Common report format for the E23 and E29b curriculum comparisons."""
import csv
import json
import sys
from .control import ROOT


def table(path,output):
    data=json.loads(path.read_text())
    out=csv.writer(output,delimiter='\t',lineterminator='\n')
    out.writerow('seed arm positions targets train_s peak_bytes cal_nll dev_nll id_precision id_recall parsed applicable changed direct strict strict_extra train_first_cal_min train_first_last_cal tail_clip'.split())
    for seed,v in data.get('seeds',data).items():
        for arm,r in v['arms'].items():
            t,m=r['train'],r['metrics']
            out.writerow([seed,arm,t['positions'],sum(z['targets'] for z in t['stages']),round(t['wall_s'],3),
                          t['peak'],m['calibration']['nll'],m['holdout']['nll'],m['precision'],m['recall'],
                          r['raw']['parsed'],r['audit']['applicable'],r['audit']['changed'],r['raw']['direct'],
                          r['strict'],r['strict_new'],t['stages'][0]['cal_min'],t['stages'][0]['cal'],
                          t['stages'][1]['clipped']])


if __name__=='__main__':
    key=sys.argv[1]
    if key not in ('joint-main','joint-extended','kernel-summary'):
        raise ValueError('unknown report')
    table(ROOT/(key+'.json'),sys.stdout)
