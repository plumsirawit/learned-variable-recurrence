"""Independent readout for E9 pooled draws and E13 verification ablations."""
import json
import sys
from .control import start,blocked
from .data import sha
from .direct import OUT as DIRECT
from .metrics import paired
from .replication_report import interval
from .slate import CHEAP,NEURAL,OUT as SLATE,POST,support


def read(p):
    if blocked():
        raise SystemExit('stopped')
    return json.loads(p.read_text())


def compare(rows,a,b):
    return dict(paired(a,b),delta=len(a)-len(b),interval_pp=interval(rows,a,b))


def slate():
    rows,ids=support()
    sites={i:rows[i][0] for i in ids}
    arms={}
    scores={}
    for arm in CHEAP+NEURAL:
        data=read(SLATE/arm/'slots.json')
        stats=data['stats']
        outcomes={k:set() for k in (1,2,4,8)}
        for i in ids:
            actions=data['actions'][str(i)]
            if len(actions)!=8:
                raise ValueError('incomplete slate')
            row,prefix=rows[i]
            context=sha(json.dumps([row,prefix,POST,32]).encode())
            for j,(key,tac) in enumerate(zip(data['keys'][str(i)],actions,strict=True)):
                if key!=sha(json.dumps([context,tac]).encode()):
                    raise ValueError('action mismatch')
                result=read(SLATE/'checks'/f'{key}.json')
                if result['key']!=key:
                    raise ValueError('cache mismatch')
                if result['why']=='verified':
                    if any(result[t]['why']!='verified' for t in ('first','again')):
                        raise ValueError('missing replay')
                    for k,solved in outcomes.items():
                        if j<k:
                            solved.add(i)
        if any(v!=set(stats['solved'][str(k)]) for k,v in outcomes.items()):
            raise ValueError('incorrect total')
        arms[arm]=outcomes
        scores[arm]=dict(counts=[len(v) for v in outcomes.values()],why=stats['why'],unique=stats['unique'],
                         check_s=stats['check_s'],replay_s=stats['replay_s'],costs=stats['costs'])
    base=set.union(*(arms[arm][8] for arm in CHEAP))
    for arm in NEURAL:
        scores[arm].update(new=len(arms[arm][8]-base),exclusive=len(
            arms[arm][8]-set.union(*(v[8] for a,v in arms.items() if a!=arm))))
    pairs={a+'-vs-'+b:compare(sites,arms[a][8],arms[b][8]) for a,b in (
        ('wide-T','char-T'),('wide-J','char-J'),('wide-T','wide-J'),('char-T','char-J'))}
    return dict(arms=scores,pairs=pairs,base=len(base),union=len(set.union(*(v[8] for v in arms.values()))))


def direct():
    sites=dict(enumerate(read(DIRECT/'sites.json')))
    if len(sites)!=768:
        raise ValueError('changed sites')
    def checked(arm):
        data=read(DIRECT/arm/'summary.json')
        replay=read(DIRECT/f'{arm}-replay.json')
        solved={r['i'] for r in replay if r['again']['why']=='verified'}
        if solved!=set(data['solved']) or len(replay)!=data['status'].get('verified',0):
            raise ValueError('failed replay')
        return solved,replay,data
    base=checked('base')[0]
    names,replay,_=checked('names')
    first={r['i'] for r in replay if r['slot'].endswith('-0') and r['again']['why']=='verified'}
    if names&base:
        raise ValueError('not residual')
    output=dict(base=len(base),first=len(first),four=len(names),files=len({r['file'] for r in sites.values()}))
    for seed,parent in [(17,'char-T-10'),(29,'seed29-T-10')]:
        arms={}
        measures={}
        for arm in ('P','A','M','V'):
            run=parent if arm=='P' else f'terminal-{arm}-{seed}'
            wins,again,data=checked(run)
            if base&wins or data['eligible']!=len(sites)-len(base):
                raise ValueError('wrong support')
            arms[arm]=wins
            decode=[read(p) for p in (DIRECT/f'decode-{run}').glob('*.json')]
            measures[arm]=dict(total=len(wins),beyond1=len(wins-first),beyond4=len(wins-names),
                counts=data['status'],cold_s=data['verify_s']+sum(r['again']['seconds'] for r in again),
                decode_s=sum(b['wall_s'] for b in decode))
        output[seed]=dict(arms=measures,comparisons={b:compare(sites,arms['V'],v) for b,v in arms.items() if b!='V'})
    return output


if __name__=='__main__':
    start()
    print(json.dumps({'slate':slate,'direct':direct}[sys.argv[1]](),indent=2))
