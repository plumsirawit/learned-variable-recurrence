"""E53. Reuse the main and additional action panels with unchanged CPU decoding."""
import sys
from .control import start,atomic
from .cpu_decode import launch
from .joint_eval import support
from .long_fit import OUT,ARMS,DIGEST,SCHEDULE,name,inputs,check,budget,PARAMS
from .prospective import choose,run
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .transition import CACHE,audit


def gate():
    from . import obligation_fit as sub
    for seed in sub.SEEDS:
        info=sub.read(sub.OUT/f'{seed}.json')
        for size in PARAMS:
            tag=sub.name(size,seed,sub.MODE)
            if (sub.OUT/(tag+'.done')).read_text()!=sub.DIGEST[seed]:
                raise ValueError('preceding fits not complete')
            m=sub.check(size,seed,sub.MODE,info)
            after=[x for x in m['records'] if x['step']>m['phase']]
            if (len(after)<2 or after[-1]['objective_nll']>=after[0]['objective_nll'] or
                m['peak_bytes']>20*2**30):
                raise SystemExit('review stability before longer exposure')
            print(tag,after[0]['objective_nll'],after[-1]['objective_nll'],m['peak_bytes'])


def main(size,seed):
    tag=f'longfit-{size}-{seed}'
    meta,b=inputs(seed,'cpu')
    runs={m:name(size,seed,m) for m in ARMS}
    for m,v in runs.items():
        if (OUT/(v+'.done')).read_text()!=DIGEST[seed]:
            raise ValueError('unreceipted fit')
        check(size,seed,m,meta)
    if not (REC/tag/'whole.json').exists():
        launch(list(runs.values()),'kernel')
        evaluate(tag,runs,meta,b['draws'],schedule=SCHEDULE)
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,support())
    atomic(OUT/(tag+'.eval'),DIGEST[seed])


def additional(seed):
    if any((OUT/f'longfit-{s}-{seed}.eval').read_text()!=DIGEST[seed] for s in PARAMS):
        raise ValueError('missing main panel')
    run(choose(quiet=True),f'exposure-{seed}')
    atomic(OUT/f'additional-{seed}.eval',DIGEST[seed])


if __name__=='__main__':
    start()
    mode=sys.argv[1]
    if mode=='gate':
        gate()
    elif mode=='main':
        main(sys.argv[2],int(sys.argv[3]))
    elif mode=='additional':
        additional(int(sys.argv[2]))
    elif mode=='budget':
        print(budget(sys.argv[2]))
    else:
        raise ValueError(mode)
