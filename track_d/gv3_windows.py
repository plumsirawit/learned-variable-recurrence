"""E60b. Count local repair windows and literal file candidates. No execution."""
from collections import Counter,defaultdict
import json
import re
from .control import start,blocked,atomic,ROOT
from .data import norm,sha
from .gv3_audit import OUT,local,interaction,DECL,LEAN,ERROR,MARK,quantile

MAIN=r'(?:\./|/work/)?Main\.lean'
QUOTE=r"""(?:'([A-Za-z_]\w{0,47})'|"([A-Za-z_]\w{0,47})")"""
HERE=re.compile(r"^(?:cd +/work *&& *)?cat +(?:> *"+MAIN+r" +<< *"+QUOTE+r"|<< *"+QUOTE+r" *> *"+MAIN+r") *$")
BAD=re.compile(r'\b(?:sorry|sorryAx|axiom|admit|unsafe|macro|elab|native_decide|run_tac|run_cmd|set_option|implemented_by|extern|partial|opaque|IO|initialize)\b|#\w+')
TACTIC=re.compile(r'^(?:simp|simp_all|rfl|rw|rwa|exact|apply|constructor|linarith|norm_num|ring|omega|grind|aesop|ext|positivity|assumption|trivial|decide)\b')
STATE=re.compile(r'unsolved goals\n(.*?)(?=\n(?:\S+\.lean:\d+:|error:)|\Z)',re.S)
MARKERS={'putnam':re.compile(r'(?i)putnam'),'mini':re.compile(r'(?i)mini[-_ ]?f2f')}


def literal(cmd):
    # Whole-command pattern. No interpolation or support for arbitrary shell syntax.
    first,sep,body=cmd.partition('\n')
    if not sep or not (m:=HERE.fullmatch(first)):
        return None
    end=next(g for g in m.groups() if g)
    chunk,sep,tail=body.partition('\n'+end)
    if not sep or tail.strip() and not re.fullmatch(r'\n(?:lake +env +)?lean +(?:-j1 +)?'+MAIN+r'\s*',tail):
        return None
    return chunk


def candidate(src,name,stmt):
    if (not src or len(src)>200000 or not name or len(stmt)!=1 or BAD.search(src)
        or MARK.search(src) or not re.search(r'(?m)^import +Mathlib\b',src)):
        return None
    matches=[m for m in DECL.finditer(src) if m[1] in (name,name.split('.')[-1])]
    if len(matches)!=1:
        return None
    head,sep,tail=src[matches[0].end():].partition(':=')
    if not sep or norm(head)!=stmt[0] or not re.match(r'\s*by\b',tail):
        return None
    body=tail.strip()[2:].strip()
    return body if body else None


def edit(a,b):
    first=0
    x,y=a.splitlines(),b.splitlines()
    while first<min(len(x),len(y)) and x[first]==y[first]:
        first+=1
    stop=0
    while stop<min(len(x),len(y))-first and x[-stop-1]==y[-stop-1]:
        stop+=1
    return '\n'.join(x[first:len(x)-stop]),'\n'.join(y[first:len(y)-stop])


def stats(it,flags):
    import pyarrow.parquet as pq
    raw=json.loads((OUT/f'audit-{it}-0.json').read_bytes())
    tasks=raw['tasks']
    symbols=set(json.loads((ROOT/'alphabet.json').read_bytes())['symbols'])
    def tokens(s):
        return sum(1 if c.isascii() or c in symbols else len(c.encode()) for c in s)
    hits=defaultdict(set)
    attempts=defaultdict(set)
    values=defaultdict(list)
    families=Counter()
    snippets=set()
    links=Counter()
    f=pq.ParquetFile(local(f'iter{it}/train.parquet'))
    for batch in f.iter_batches(4,use_threads=False):
        for row in batch.to_pylist():
            if blocked():
                raise SystemExit('paused')
            t=row['task_id']
            g=row['group_id']
            if 'restricted' in flags.get(g,[]):
                continue
            name=tasks[t]['name']
            ident=(t,row['run'],row['copy'])
            def add(k):
                hits[k].add(t)
                attempts[k].add(ident)
                if g not in flags:
                    hits[k+'_clear'].add(t)
                    attempts[k+'_clear'].add(ident)
            failed=None
            last=None
            for v in interaction(row):
                if v is None:
                    failed=last=None
                    continue
                cmd,rc,out=v
                for marker,pattern in MARKERS.items():
                    if pattern.search(cmd) or pattern.search(out):
                        hits[marker+'_tool'].add(t)
                if 'Main.lean' in cmd and '<<' in cmd:
                    add('here_like')
                text=literal(cmd)
                if text:
                    add('quoted')
                    body=candidate(text,name,tasks[t]['recovered'])
                    if body:
                        add('literal')
                        values['literal_len'].append(tokens(body))
                        snippets.add(sha(body.encode()))
                        if tokens(body)<=127:
                            add('compact_body')
                        line=body.splitlines()[0].strip()
                        if TACTIC.match(line) and tokens(line)<=127:
                            add('short_first')
                            families[line.split()[0]]+=1
                        if failed:
                            old,diagnostic=failed
                            before,after=edit(old,text)
                            if before and after and tokens(after)<=127:
                                add('short_edit')
                                if tokens(before+'\n'+diagnostic)<=384:
                                    add('short_context')
                                    if LEAN.search(cmd) and rc==0 and 'sorry' not in out and not ERROR.search(out):
                                        add('clean_edit')
                                        links['clean']+=1
                    last=text
                elif 'Main.lean' in cmd and not re.fullmatch(r'(?:cd +/work *&& *)?(?:lake +env +)?lean +(?:-j1 +)?'+MAIN+r'\s*',cmd):
                    last=None
                if LEAN.search(cmd):
                    if ERROR.search(out):
                        failed=(last,out) if last else None
                        if 'unsolved goals' in out and '⊢' in out:
                            for m in STATE.finditer(out):
                                s=m[1].strip()
                                if '⊢' in s and len(s)<=16384:
                                    values['goal_len'].append(tokens(s))
                                    add('goal')
                                    if tokens(s)<=384:
                                        add('short_goal')
                    elif rc==0 and 'sorry' not in out:
                        if last and candidate(last,name,tasks[t]['recovered']):
                            add('clean_literal')
                        failed=None
    return dict(tasks={k:len(v) for k,v in hits.items()},attempts={k:len(v) for k,v in attempts.items()},
                unique_bodies=len(snippets),sizes={k:quantile(v) for k,v in values.items()},families=len(families),links=links)


if __name__=='__main__':
    start()
    flags=json.loads((OUT/'summary-0.json').read_bytes())['flags']
    for it in (1,2):
        x=stats(it,flags)
        print(it,x,flush=True)
        atomic(OUT/f'windows-{it}.json',json.dumps(x,indent=2))
