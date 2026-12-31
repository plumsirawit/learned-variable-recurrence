"""E24 portable summary with standalone time and unique-call matched contrasts."""
import csv
import json
import sys
from .control import ROOT


def summarize(output):
    tab=csv.writer(output,delimiter='\t',lineterminator='\n')
    tab.writerow('seed branch policy comparator solve1 solve2 solve4 solve8 extra8 calls repeats cold_s repeat_s early_calls early_s matched_calls matched_delta matched_new_delta interval_low_pp interval_high_pp'.split())
    for seed in (29,41):
        report=json.loads((ROOT/f'restart-{seed}-report.json').read_text())
        def row(branch,key,ref,score,match):
            vals=[*score['prefix'],score['extra'],score['calls'],score['replays'],
                  round(score['seconds'],2),round(score['replay_seconds'],2),
                  score['early_calls'],round(score['early_seconds'],2)]
            effect=match['effect']
            tab.writerow([seed,branch,key,ref,*vals,match['calls'],match['x']-match['y'],
                          match['x_new']-match['y_new'],*[round(v,3) for v in effect['interval_pp']]])
        for tag,r in report['arms'].items():
            size,arm,_,draw=tag.split('-')
            for b in 'rs':
                ref=('large' if size=='pilot' else 'pilot')+'-'+arm
                pair=report['pairs'][f'{arm}-{seed}-{draw}-{b}']['calls']
                if size=='large':
                    row(b,tag,ref,r[b],pair)
                ref=size+'-T'
                if arm=='C':
                    row(b,tag,ref,r[b],report['pairs'][f'{size}-{seed}-{draw}-{b}']['calls'])
                else:
                    p=report['pairs'][f'{size}-{seed}-{draw}-{b}']['calls']
                    reverse=dict(calls=p['calls'],x=p['y'],y=p['x'],x_new=p['y_new'],y_new=p['x_new'],
                                 effect=dict(interval_pp=[-q for q in p['effect']['interval_pp'][::-1]]))
                    row(b,tag,size+'-C',r[b],reverse)
                if draw=='0':
                    for m in ('restart','sizes','curricula'):
                        item=report['strategies'][tag+'-'+b+'-'+m]
                        row(b,tag+'-'+m,tag,item['score'],item['vs_first'])
            if draw=='0':
                z=report['strategies'][tag+'-state']
                row('conditional',tag+'-s',tag+'-r',r['s'],z['state_vs_root'])
                row('conditional',tag+'-mix',tag+'-r',z['mix'],z['mix_vs_root'])


if __name__=='__main__':
    summarize(sys.stdout)
