"""Fixed target, fixed context counterfactuals. Never use target length to pick a window."""
from collections import Counter
import json
import sys
import time
from .capacity import V2
from .capacity_metrics import reference, identifiers, arguments, score
from .capacity_panel import roots, PANEL
from .chars import read
from .control import ROOT, atomic, blocked, start
from .data import sha
from .recipe_data import OUT
from .scale_eval import load
from .train import SEP, END


def visible(alphabet, ids):
    for k in range(4):
        try:
            return set(identifiers(alphabet.decode(ids[k:])))
        except UnicodeDecodeError:
            pass
    raise ValueError('invalid goal encoding')


def count(alphabet, rows, vocab=False):
    stats = Counter()
    for i, (g,a) in enumerate(rows):
        if i%1024==0 and blocked():
            raise SystemExit('paused')
        x, y = alphabet.encode(g), alphabet.encode(a)
        stats['raw'] += 1
        if len(y)>127:
            stats['excluded'] += 1
            continue
        stats['eligible'] += 1
        stats['goal_tokens'] += len(x)
        stats['lost_tokens'] += max(0,len(x)-384)
        stats['truncated'] += int(len(x)>384)
        stats['short_action'] += int(len(y)<=63)
        if vocab:
            args = arguments(a)
            full = set(identifiers(g))
            part = visible(alphabet, x[-384:])
            stats['arg_tokens'] += sum(args.values())
            stats['in_goal'] += sum(n for k,n in args.items() if k in full)
            stats['lost_args'] += sum(n for k,n in args.items() if k in full-part)
    return stats


def context(model, rows, alphabet):
    packed = [(alphabet.encode(g),alphabet.encode(a)) for g,a in rows]
    result = {}
    for label, cap, windows in [('all',127,(128,384)), ('short',63,(128,384,448))]:
        for subset in (False,True):
            for w in windows:
                batch = [(x[-w:]+[SEP]+y,[-100]*min(len(x),w)+y+[END])
                         for x,y in packed if len(y)<=cap and (not subset or len(x)>384)]
                key = f'{label}-{"trunc" if subset else "any"}-{w}'
                result[key] = score(model,batch)
    return result


def aligned():
    rows = roots()
    if [dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode())) for r,p in rows] != json.loads((PANEL/'sites.json').read_text()):
        raise ValueError('panel drift')
    return rows, reference(rows)


def main(runs):
    start()
    alpha = read()
    rows, refs = aligned()
    pairs = [(r['goal'], a) for (r,p),a in zip(rows,refs,strict=True)]
    if not runs:
        raw = (V2/'pairs.json').read_bytes()
        if sha(raw)!=json.loads((V2/'data_summary.json').read_text())['pairs_sha256']:
            raise ValueError('pool drift')
        meta = dict(train=count(alpha,json.loads(raw)), dev=count(alpha,pairs,True))
        atomic(OUT/'truncation.json',json.dumps(meta,indent=2))
        print(meta)
    for run in runs:
        begin, cpu = time.monotonic(), time.process_time()
        values = context(load(run), pairs, alpha)
        stats = dict(run=run,scores=values,wall_s=time.monotonic()-begin,cpu_s=time.process_time()-cpu)
        atomic(OUT/f'context-{run}.json',json.dumps(stats,indent=2))
        print(run, {k:round(v['nll'],5) for k,v in values.items()}, flush=True)


if __name__=='__main__':
    main(sys.argv[1:])
