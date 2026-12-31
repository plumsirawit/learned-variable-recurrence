"""Print development readouts without assuming a generated identifier or exact match."""
import json
import sys
from .control import start


def display(report):
    head = ['arm','nll','exact','head','id_p','id_r','parsed','app','chg','direct','post','extra',
            'beyond','scripts','multiline','line_candidates','decode_s']
    print('fixed',report['controls'],'expanded',report['expanded'])
    print('\t'.join(head))
    def number(value):
        return '-' if value is None else f'{value:.4f}'
    for name,r in report['arms'].items():
        m,a,c = r['metrics'],r['raw'],r['audit']
        row = [name,number(m['holdout']['nll']),m['ids'].get('exact',0),m['ids'].get('head',0),
               number(m['precision']),number(m['recall']),a['parsed'],c['applicable'],c['changed'],
               a['direct'],a['post'],r['extra'],r['beyond'],r['whole_count'],r['multiline'],
               r['line_candidates'],round(m['decode_s'])]
        print('\t'.join(map(str,row)))
    for name,pair in report['pairs'].items():
        print(name,end='')
        for key in ('combined','applicable','changed'):
            item = pair[key]
            print(' ',key,item['delta'],[round(x,2) for x in item['interval_pp']],end='')
        print()


if __name__=='__main__':
    start()
    display(json.load(sys.stdin))
