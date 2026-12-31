"""Compact E20 statistics for reporting with full three-seed trajectories."""
import csv
import json
import sys
from .control import ROOT


def table(path,output):
    data=json.loads(path.read_text())
    writer=csv.writer(output,delimiter='\t',lineterminator='\n')
    writer.writerow('seed arm lr cal_nll dev_nll id_precision id_recall parsed applicable changed direct strict strict_extra self_contained train_s peak_GB stage step updates grad_mean clip cal_curve train_curve rms_in rms_out embed_step qkv_step down_step'.split())
    for seed,s in data['seeds'].items():
        for arm,a in sorted(s['arms'].items()):
            m,t=a['metrics'],a['train']
            fixed=[seed,arm,a['rate'],m['calibration']['nll'],m['holdout']['nll'],m['precision'],m['recall'],
                   a['raw']['parsed'],a['audit']['applicable'],a['audit']['changed'],a['raw']['direct'],
                   a['strict'],a['strict_new'],a['whole'],t['wall_s'],t['peak']/1e9]
            for j,p in enumerate(t['stages']):
                for r in [p['first'],p['last']]:
                    idx=max(int(k.split('.')[0]) for k in r if k.endswith('.output'))
                    writer.writerow(fixed+[j+1,r['step'],sum(x['updates'] for x in t['records']
                        if p['first']['step']<=x['step']<=p['last']['step']),p['grad'],p['clipped'],p['cal'],
                        p['train'],r['0.input'],r[str(idx)+'.output'],r['embed.relative_step'],
                        r['0.qkv.relative_step'],r['0.down.relative_step']])


if __name__=='__main__':
    table(ROOT/'pretrain-final.json',sys.stdout)
