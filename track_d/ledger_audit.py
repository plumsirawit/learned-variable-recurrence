"""Audit an immutable snapshot of the engineering receipts without loading model weights."""
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from .control import ROOT,COORD,blocked,start
from .data import sha

REPORTS=Path(__file__).resolve().parents[1]/'reports/track_d'


def artifacts(data):
    records={}
    for line in data.decode().splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (.+)',line)
        if not m or Path(m[2]).is_absolute() or '..' in Path(m[2]).parts:
            raise ValueError('manifest syntax')
        if records.setdefault(m[2],m[1])!=m[1]:
            raise ValueError('conflicting digests')
    total=0
    drift=[]
    for name,expected in records.items():
        path=ROOT/name
        if not path.resolve().is_relative_to(ROOT) or not path.is_file():
            raise ValueError('missing or external '+name)
        h=sha256()
        with path.open('rb') as f:
            while buf:=f.read(4<<20):
                if blocked():
                    raise SystemExit('stopped')
                h.update(buf)
                total+=len(buf)
        if h.hexdigest()!=expected:
            drift.append(name)
    return dict(manifest=sha(data),rows=len(data.splitlines()),files=len(records),bytes=total,drift=drift)


def reconcile(data,turns):
    items=list(csv.DictReader(io.StringIO(data.decode()),delimiter='\t'))
    if len({r['id'] for r in items})!=len(items):
        raise ValueError('repeated ledger IDs')
    charges=Counter()
    hours=Counter()
    cpu=Decimal(0)
    unmeasured=[]
    for r in items:
        h=Decimal(r['gpu_h'])
        if r['cpu_seconds']=='NA':
            unmeasured.append(r['id'])
            r['cpu_seconds']='0'
        if h<0 or Decimal(r['cpu_seconds'])<0 or Decimal(r['wall_s'])<0:
            raise ValueError('negative charge')
        if h:
            charges[h]+=1
        cpu+=Decimal(r['cpu_seconds'])
        hours[r['id'][:2]]+=h
    used=Counter()
    last=None
    for t in turns:
        a,b=map(datetime.fromisoformat,(t['start'],t['end']))
        if b<a or (last and a<last):
            raise ValueError('overlapping Track D turns')
        last=b
        h=Decimal(str(t['gpu_h']))
        if abs((b-a).total_seconds()-float(h)*3600)>2:
            raise ValueError('ticket duration '+t['name'])
        used[h]+=1
    if charges!=used:
        raise ValueError(('ledger mismatch',charges-used,used-charges))
    return dict(ledger=sha(data),rows=len(items),tickets=len(turns),cpu_s=float(cpu),missing_cpu=unmeasured,
                hours={k:float(v) for k,v in hours.items()},total_h=float(sum(hours.values())))


if __name__=='__main__':
    start()
    from .capacity import BUDGET_HOURS,usage
    turns=[t for line in (COORD/'usage.jsonl').read_text().splitlines()
           if (t:=json.loads(line))['agent']=='codex']
    medium=usage()
    if not all(t in turns for t in medium):
        raise ValueError('usage changed')
    result=reconcile((REPORTS/'ledger.tsv').read_bytes(),turns)
    for name,group,limit in [('medium',medium,BUDGET_HOURS),('depth',[t for t in turns if t['name'].startswith('d0-depth-')],9)]:
        s=sum(Decimal(str(t['gpu_h'])) for t in group)
        if s>limit:
            raise ValueError('charge above limit')
        result[name]=dict(tickets=len(group),hours=float(s))
    result['artifacts']=artifacts((REPORTS/'artifacts.sha256').read_bytes())
    print(json.dumps(result,indent=2))
    if result['artifacts']['drift']:
        raise ValueError('artifact drift')
