"""E8a. One reviewed action plus the same deterministic finisher on every subgoal."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import re
import resource
import sys
import time

from .control import ROOT, SHARED, start, blocked, atomic
from .data import sha
from .dev import SAFE, BAD, IDENT, _compile
from .scale_panel import OUT, roots

DEST = ROOT/'cleanup'
FIXED = ('skip','simp','ext','lexical')
ARMS = (*FIXED,'human','T','J')
POST = '\n  all_goals first | (simp_all; done) | (aesop; done) | (grind; done)'
EXCLUDE = re.compile(r'\b(?:unsafe|macro|syntax|set_option|initialize|elab|run_cmd|theorem|'
                     r'example|def|instance|open|import|section|end|termination_by|partial|'
                     r'eval|let|show|have|match|exact\?|simp\?)\b')


def allowed(tac, name):
    if (not tac or len(tac)>512 or BAD.search(tac) or EXCLUDE.search(tac) or
            name in tac.split() or '\n' in tac or '\r' in tac):
        return False
    if SAFE.fullmatch(tac) or tac in ('skip','classical','simp_rw','push_neg','dsimp','ring_nf'):
        return True
    head,space,tail = tac.partition(' ')
    if not space or not tail:
        return False
    if head in ('intro','rintro','ext','subst','cases','induction','nontriviality','unfold'):
        return all(re.fullmatch(IDENT,s) for s in tail.split(' '))
    if head in ('apply','refine','exact','simpa'):
        if head=='simpa':
            if not tail.startswith('using '):
                return False
            tail = tail[6:]
        return all(s=='?_' or re.fullmatch('@?'+IDENT,s) for s in tail.split(' '))
    if head in ('rw','rwa','simp','dsimp','simp_rw'):
        if head in ('simp','dsimp'):
            tail = tail.removeprefix('only ')
        terms,sep,loc = tail.partition(' at ')
        if sep and not (loc=='*' or re.fullmatch(IDENT,loc)):
            return False
        if not (terms.startswith('[') and terms.endswith(']')):
            return False
        return all(t=='*' or re.fullmatch(r'(?:← ?)?'+IDENT+r'(?: '+IDENT+r')*',t)
                   for t in terms[1:-1].split(', '))
    return False


def verify(prefix,name,tac):
    if not allowed(tac,name):
        return dict(why='unsupported',seconds=0.)
    return _compile(prefix,name,tac+POST)


def proposals(rows,ids,arm):
    if arm in ('T','J'):
        runs = json.loads((OUT/'char-calibration.json').read_text())['selected']
        run, = [r for r in runs if r.startswith(f'char-{arm}-')]
        batch = json.loads((OUT/f'{run}-greedy.json').read_text())['rows']
        return {i:r['tactic'] for i,r in zip(ids,batch,strict=True)}
    if arm=='human':
        refs = {(r['file'],r['decl_line']):r for line in gzip.open(SHARED/'mathlib_ds/dev.jsonl.gz')
                if (r:=json.loads(line))['first']}
        result = {}
        for i in ids:
            r,_ = rows[i]
            ref = refs[r['file'],r['decl_line']]
            if ref['goal']!=r['goal']:
                raise ValueError('misaligned diagnostic')
            result[i]=ref['tactic']
        return result
    if arm=='lexical':
        return {i:json.loads((OUT/f'lexical/proposal-{i}.json').read_text())['actions'][0][0]
                for i in ids}
    if arm not in FIXED:
        raise ValueError(arm)
    return dict.fromkeys(ids,arm)


def stage(arm,rows,ids):
    start_time = time.monotonic()
    cpu = time.process_time()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    actions = proposals(rows,ids,arm)
    dest = DEST/arm
    dest.mkdir(exist_ok=True,parents=True)

    def work(i):
        if blocked():
            return
        row,prefix = rows[i]
        tac = actions[i]
        key = sha(json.dumps([row,prefix,tac,POST]).encode())
        path = dest/f'{i}.json'
        if not path.exists():
            initial = verify(prefix,row['decl'],tac)
            again = None
            if initial['why']=='verified':
                if blocked():
                    return
                again = verify(prefix,row['decl'],tac)
            status = 'replay_failed' if again and again['why']!='verified' else initial['why']
            atomic(path,json.dumps(dict(key=key,initial=initial,again=again,why=status)))
        r = json.loads(path.read_text())
        if r['key']!=key:
            raise ValueError('stale result')
        return r

    with ThreadPoolExecutor(max_workers=5) as pool:
        records = list(pool.map(work,ids))
    if None in records:
        raise SystemExit('paused')
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    stats = dict(arm=arm,eligible=len(ids),solved=[i for i,r in zip(ids,records) if r['why']=='verified'],
                 counts=Counter(r['why'] for r in records),
                 verify_s=sum(r['initial']['seconds'] for r in records),
                 replay_s=sum(r['again']['seconds'] for r in records if r['again']),
                 wall_s=time.monotonic()-start_time,
                 cpu_s=time.process_time()-cpu+after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)
    atomic(dest/'summary.json',json.dumps(stats))
    print(stats,flush=True)


if __name__=='__main__':
    start()
    rows = roots()
    base = set(json.loads((OUT/'base/summary.json').read_text())['solved'])
    ids = [i for i in range(512) if i not in base]
    if len(ids)!=453:
        raise ValueError('support changed')
    for arm in sys.argv[1:] or ARMS:
        if arm not in ARMS:
            raise ValueError(arm)
        if not (DEST/arm/'summary.json').exists():
            stage(arm,rows,ids)
