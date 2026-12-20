"""E60. Offline structural audit only. All tool calls, outputs and source are untrusted text."""
from collections import Counter,defaultdict
import json
import re
import sys
from .control import ROOT,SHARED,start,blocked,atomic
from .data import sha,norm,overlap_index
from .gv3_fetch import OUT,local,REV
from .kimina import VALID

PROTECTED=re.compile(r'The protected declaration is ([^\n ]{1,384})\. Its statement')
ENTRY=re.compile(r'PALOMAR-\d{4}-\d{2}-\d{2}-\d+-v\d+')
DECL=re.compile(r'(?m)^[ \t]*(?:protected |noncomputable )?(?:theorem|lemma)\s+([\w.\']+)')
MARK=re.compile(r'(?i)\b(?:putnam\w*|mini[_ -]?f2f\w*|proofnet\w*|fate[-_][xh]|arxivlean\w*)\b')
SENSITIVE=re.compile(r'(?i)cryptograph|cryptanaly|discrete.?log|elliptic.?curve|\b(?:RSA|AES|ECDH|ML.KEM)\b')
LEAN=re.compile(r'(?:^|[;&| \n])(?:lake +env +)?lean +(?:[-\w=]+ +)*(?:\./|/work/)?Main\.lean\b')
ERROR=re.compile(r'Main\.lean:\d+:\d+:\s*error')
READ=re.compile(r'(?<!\w)cat +(?:\./|/work/)?Main\.lean\b')
WRITE=re.compile(r'(?:>+ *[^\n ]*Main\.lean|\b(?:sed +-i|python3?|perl|tee|mv|cp|patch|apply_patch)\b)')
START=re.compile(r'(?m)^[ \t]*(?:\d+[ \t]+)?(?:import|module)\b')


def task_name(messages):
    if len(messages)<2 or messages[1]['role']!='user':
        return ''
    m=PROTECTED.search(messages[1]['content'] or '')
    return m[1] if m else ''


def headers(text,name):
    if 'sorry' not in text or not name:
        return []
    text=re.sub(r'(?m)^[ ]*\d+\t','',text)
    matches=[]
    for m in DECL.finditer(text):
        if m[1] not in (name,name.split('.')[-1]):
            continue
        body=text[m.end():m.end()+8192]
        stmt,sep,rest=body.partition(':=')
        if (not sep or not re.match(r'\s*(?:by\s+)?sorry\b',rest)
            or not stmt.strip() or re.search(r'--|/-|\b(?:theorem|lemma|where|def|let|sorry|by)\b',stmt)
            or any(stmt.count(a)!=stmt.count(b) for a,b in ('()','[]','{}','⦃⦄'))):
            continue
        matches.append(norm(stmt))
    return matches


def interaction(row):
    calls={}
    for msg in row['messages']:
        if msg['role']=='assistant':
            for c in msg['tool_calls'] or []:
                fun=c.get('function') or {}
                args=fun.get('arguments')
                if fun.get('name')=='bash' and isinstance(args,dict) and isinstance(args.get('command'),str):
                    calls[c['id']]=args['command']
        if msg['role']!='tool':
            continue
        cmd=calls.pop(msg.get('tool_call_id'),None)
        try:
            resp=json.loads(msg['content'])
        except (ValueError,TypeError):
            resp=None
        if cmd is None or not isinstance(resp,dict) or not isinstance(resp.get('output'),str):
            yield None
        else:
            yield cmd,resp.get('returncode'),resp['output']


def quantile(values):
    s=sorted(values)
    return [s[round(i*(len(s)-1))] for i in (0,.1,.5,.9,1)] if values else []


def bindings():
    source=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(source)!=json.loads((ROOT/'data_summary.json').read_bytes())['dev_sha']:
        raise ValueError('dev drift')
    rows=list(map(json.loads,source.splitlines()))
    paths=sorted(VALID.glob('*.lean'))
    if len(paths)!=244:
        raise ValueError('valid drift')
    mini=[dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in paths]
    return {r['decl'] for r in rows},{p.stem for p in paths},overlap_index(rows),overlap_index(mini)


def process(it,n):
    import pyarrow.parquet as pq
    source=local(f'iter{it}/train.parquet')
    f=pq.ParquetFile(source)
    attrs=set(ENTRY.findall(local('ATTRIBUTION.md').read_text()))
    observed=defaultdict(set)
    tasks={}
    summaries={}
    flags=defaultdict(set)
    for b in f.iter_batches(4,use_threads=False):
        for row in b.to_pylist():
            if blocked():
                raise SystemExit('paused')
            task=row['task_id']
            name=task_name(row['messages'])
            group=row['group_id']
            ref=ENTRY.search(row['key'])
            if row['task_source']=='palomar' and (not ref or ref[0] not in attrs):
                flags[group].add('unattributed')
            identity=dict(group=group,source=row['task_source'],kind=row['kind'],key=row['key'],
                          name=name,q=row['qwen_proved'],attempts=row['qwen_attempts'])
            if tasks.setdefault(task,identity)!=identity:
                flags[group].add('inconsistent')
            if not name:
                flags[group].add('unnamed')
            if SENSITIVE.search(name+' '+row['key']):
                flags[group].add('restricted')
            aid=(task,row['run'],row['copy'])
            seg=row['segment']
            entry=summaries.setdefault(aid,{})
            if seg in entry:
                raise ValueError('duplicate segment')
            counters=Counter()
            if 'restricted' not in flags[group]:
                # Only shape and marker tests. Never interpret shell commands.
                clean=seg==0
                for v in interaction(row):
                    if v is None:
                        counters['unknown_tool']+=1
                        clean=False
                        continue
                    cmd,rc,output=v
                    counters['tools']+=1
                    if MARK.search(cmd) or MARK.search(output):
                        flags[group].add('marker')
                    if clean and 'Main.lean' in cmd and START.search(output) and 'sorry' in output:
                        for stmt in headers(output,name):
                            observed[task].add(stmt)
                    if WRITE.search(cmd):
                        clean=False
                    if LEAN.search(cmd):
                        counters['compiles']+=1
                        if ERROR.search(output):
                            counters['error']+=1
                            if 'unsolved goals' in output and '⊢' in output:
                                counters['goal']+=1
                        if rc==0 and 'sorry' not in output and not ERROR.search(output):
                            counters['clean_exit']+=1
                            if counters['error']:
                                counters['later_clean']+=1
                    if name and name.split('.')[-1] in output and READ.search(cmd) and 'sorry' not in output and DECL.search(output):
                        counters['possible_final']+=1
                for msg in row['messages']:
                    if MARK.search(msg.get('content') or '') or MARK.search(msg.get('reasoning_content') or ''):
                        flags[group].add('marker')
            entry[seg]=dict(expected=row['segments'],tokens=row['num_tokens'],loss=row['loss_tokens'],
                            messages=len(row['messages']),summary=row['summary'],counts=dict(counters))
        if n and sum(map(len,summaries.values()))>=n:
            break
    rows=[x for v in summaries.values() for x in v.values()]
    if not n and len(rows)!=f.metadata.num_rows:
        raise ValueError('lost rows')
    for t,x in tasks.items():
        x['recovered']=sorted(observed[t])
    attempts=[]
    for (task,run,copy),d in summaries.items():
        expected={v['expected'] for v in d.values()}
        complete=len(expected)==1 and set(d)==set(range(next(iter(expected))))
        if not complete:
            flags[tasks[task]['group']].add('missing_segment')
        attempts.append(dict(task=task,run=run,copy=copy,complete=complete,segments=d))
    counts=Counter()
    for a in attempts:
        counts.update(set(k for v in a['segments'].values() for k,z in v['counts'].items() if z))
    report=dict(tasks=len(tasks),groups=len({r['group'] for r in tasks.values()}),rows=len(rows),attempts=len(attempts),
                tokens=sum(r['tokens'] for r in rows),loss=sum(r['loss'] for r in rows),
                lengths=quantile([r['tokens'] for r in rows]),loss_lengths=quantile([r['loss'] for r in rows]),
                tools=sum(r['counts'].get('tools',0) for r in rows),coverage=counts,
                sources=Counter(r['source'] for r in tasks.values()),attempt_counts=Counter(r['attempts'] for r in tasks.values()),
                flags=Counter(k for group in flags.values() for k in group),
                headers=Counter(len(s) for s in observed.values()),multi=sum(len(a['segments'])>1 for a in attempts))
    print(it,report,flush=True)
    return dict(report=report,tasks=tasks,attempts=attempts,flags={k:sorted(v) for k,v in flags.items() if v})


def main(n):
    start()
    local('README.md')
    dev,mini,near,near_mini=bindings()
    data={}
    for it in (1,2):
        x=process(it,n)
        data[it]=x
        atomic(OUT/f'audit-{it}-{n}.json',json.dumps(x))
    flags=defaultdict(set)
    all_tasks={}
    for it,x in data.items():
        for g,f in x['flags'].items():
            flags[g].update(f)
        for t,rec in x['tasks'].items():
            group=rec['group']
            obj=all_tasks.setdefault(t,dict(group=group,names=set(),statements=set(),sources=set()))
            if obj['group']!=group:
                raise ValueError('cross-round group mismatch')
            obj['statements'].update(rec['recovered'])
            obj['names'].add(rec['name'])
            obj['sources'].add(rec['source'])
            if rec['source']!='palomar':
                flags[group].add('competition')
    for t,obj in all_tasks.items():
        g=obj['group']
        for name in obj['names']:
            if name in dev or name.split('.')[-1] in dev:
                flags[g].add('dev_name')
            if name in mini or name.split('.')[-1] in mini:
                flags[g].add('valid_name')
        if len(obj['statements'])!=1:
            flags[g].add('ambiguous' if obj['statements'] else 'missing')
        for s in obj['statements']:
            if near(s):
                flags[g].add('dev_statement')
            if near_mini(s):
                flags[g].add('valid_statement')
    groups={x['group'] for x in all_tasks.values()}
    out=dict(revision=REV,tasks=len(all_tasks),groups=len(groups),
        recovered=Counter(len(v['statements']) for v in all_tasks.values()),
        shared_tasks=len(data[1]['tasks'].keys()&data[2]['tasks'].keys()),
        issues=Counter(f for fs in flags.values() for f in fs),
        unflagged=sum(not flags[g] for g in groups))
    print(out,flush=True)
    atomic(OUT/f'summary-{n}.json',json.dumps(dict(out,flags={k:sorted(v) for k,v in flags.items() if v}),indent=2))


if __name__=='__main__':
    main({'pilot':64,'full':0}[sys.argv[1]])
