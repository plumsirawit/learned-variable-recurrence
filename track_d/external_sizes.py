"""Descriptive volume only. Keep external data outside the student and verifier."""
from collections import Counter
import json
import math
import re
import time

from lean_corpus.schema import read_tables, validate
from .acquire_external import DEST
from .control import ROOT, start, atomic, blocked
from .data import sha
from .external import ADMIT, HINT, DECL


def length(text, chars):
    return sum(1 if c.isascii() or c in chars else len(c.encode()) for c in text)


def describe(vals):
    vals = sorted(vals)
    return dict(n=len(vals),tokens=sum(vals),p50=vals[len(vals)//2],p95=vals[math.ceil(len(vals)*.95)-1],
                over512=sum(v>512 for v in vals),over2048=sum(v>2048 for v in vals))


def study(label, index, chars):
    folder = DEST/('survey-fences' if label=='SFT_dataset_v2' else 'survey-v2')/label
    tables = read_tables(folder)
    validate(tables)
    sources = {r['id']:r['formal_statement'] for r in tables['problems']}
    counts = Counter()
    sizes, bodies, candidates = [], [], set()
    for i,r in enumerate(tables['proofs']):
        if i%500==0 and blocked():
            raise SystemExit('paused')
        proof = r['formal_proof']
        src = sources[r['problem_id']]
        if r['verification_status']!='unverified' or not re.search(r':=\s*by sorry$',src) or not proof.startswith('by'):
            raise ValueError('unexpected format')
        if ADMIT.search(proof):
            counts['forbidden']+=1
            continue
        head = src[:-len('by sorry')]
        body = proof[2:].strip()
        candidates.add(r['problem_id'])
        key = sha(' '.join(head[DECL.search(head).end():].rsplit(':=',1)[0].split()).encode())
        index.setdefault(key,set()).add(label)
        sizes.append(length(head+proof,chars)+1)
        bodies.append(length(body,chars)+1)
        counts['multiline']+=int('\n' in body)
        counts['short']+=int(bodies[-1]<=128)
    return dict(identities=len(tables['proofs']),kept_problems=len(candidates),counts=counts,
                with_header=describe(sizes),body=describe(bodies),
                parquet_bytes=sum(p.stat().st_size for p in folder.glob('*.parquet')))


if __name__=='__main__':
    start()
    now = time.monotonic()
    raw = (ROOT/'alphabet.json').read_bytes()
    chars = set(json.loads(raw)['symbols'])
    index = {}
    results = {label:study(label,index,chars) for label in HINT}
    report = dict(alphabet=sha(raw),sources=results,wall_s=time.monotonic()-now,
                  provisional_overlap=sum(len(x)>1 for x in index.values()))
    atomic(DEST/'sizes.json',json.dumps(report,indent=2))
    print(report)
