"""E26. Pinned Order subdirectory, read-only text inventory before any local port."""
from collections import Counter
import json
import re
import subprocess
import time

from .control import start, blocked, atomic
from .data import sha
from .tau_sample import REV, REPO, OUT, fetch, tree

DEST=OUT.parent/'tau-order'
EXCLUDE=re.compile(r'putnam|mini.?f2f|proofnet|olympiad|benchmark|(?<![a-z])(?:imo|aime|amc)\d*\b|crypt',re.I)
UNSAFE=re.compile(r'\b(?:sorry|admit|axiom|sorryAx|unsafe|opaque|native_decide|run_tac|run_cmd|elab|macro|initialize|extern|syntax|deriving|implemented_by|partial|IO|Lean|MetaM|ofReduceBool|ofReduceNat)\b|#\w+|set_option\s+(?:debug|trust|allow|compiler|autoImplicit)|\bimport\s+all\b')
IMPORT=re.compile(r'(?m)^\s*(?:(?:public|meta|private)\s+)*import\s+([\w.]+)[ \t]*$')
HEADER=re.compile(r'(?m)^[ \t]*(?:(?:private|public|protected|nonrec)\s+|@\[[^\n]*?\]\s*)*(?:theorem|lemma)\s+([\w.\']+)')
LICENSE='b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1'


def uncomment(text):
    # Reject unsupported strings, quoted names and malformed or ambiguous comments.
    if '"' in text or '«' in text or '»' in text:
        return None
    depth=0
    i=0
    buf=[]
    while i<len(text):
        if text.startswith('/-',i):
            depth+=1
            i+=2
            buf.append(' ')
        elif text.startswith('-/',i):
            if not depth:
                return None
            depth-=1
            i+=2
        elif not depth and text.startswith('--',i):
            j=text.find('\n',i)
            i=len(text) if j==-1 else j
        else:
            buf.append(text[i] if not depth or text[i]=='\n' else ' ')
            i+=1
    return None if depth else ''.join(buf)


def inventory(path,item):
    for delay in (0,3,15):
        if blocked():
            raise SystemExit('stopped')
        time.sleep(delay)
        try:
            raw=fetch(path,item)
            break
        except subprocess.CalledProcessError:
            if delay==15:
                raise
    text=raw.decode()
    clean=uncomment(text)
    flags=[]
    if 'Apache 2.0 license' not in text[:500]:
        flags.append('license')
    if EXCLUDE.search(text):
        flags.append('excluded')
    if clean is None:
        flags.append('lexical')
        clean=''
    if UNSAFE.search(clean):
        flags.append('restricted')
    imports=IMPORT.findall(clean)
    if not imports or len(imports)!=len(re.findall(r'\bimport\b',clean)):
        flags.append('imports')
    tau=[s for s in imports if s.startswith('TauCeti.')]
    if any(not s.startswith(('Mathlib.','TauCeti.')) for s in imports):
        flags.append('other')
    headers=HEADER.findall(clean)
    if not headers or len(headers)!=len(re.findall(r'\b(?:theorem|lemma)\b',clean)):
        flags.append('headers')
    return dict(path=path,blob=item['sha'],sha256=sha(raw),bytes=len(raw),chars=len(text),
                imports=imports,tau=tau,headers=headers,flags=flags)


def main():
    start()
    DEST.mkdir(exist_ok=True)
    t=time.monotonic()
    root=tree(REV)
    if sha(fetch('LICENSE',root['LICENSE']))!=LICENSE:
        raise ValueError('license drift')
    tree_id=tree(root['TauCeti']['sha'])['Order']['sha']
    obj=tree(tree_id,True)
    files=[k for k,r in obj.items() if k.endswith('.lean') and r['mode']=='100644']
    if len(files)!=192 or sum(obj[k]['size'] for k in files)!=1325633:
        raise ValueError('different sample')
    rows=[]
    for k in sorted(files):
        if EXCLUDE.search(k) or not re.fullmatch('[A-Za-z0-9_./-]+',k) or '..' in k:
            continue
        if not (OUT/(obj[k]['sha']+'.blob')).exists():
            time.sleep(.5)
        rows.append(inventory('TauCeti/Order/'+k,obj[k]))
        if len(rows)%32==0:
            print(len(rows),len([r for r in rows if not r['flags'] and not r['tau']]),flush=True)
    stats=dict(files=len(rows),bytes=sum(r['bytes'] for r in rows),distinct=len({r['sha256'] for r in rows}),
               flags=Counter(f for r in rows for f in r['flags']),headers=sum(len(r['headers']) for r in rows),
               leaves=sum(not r['flags'] and not r['tau'] for r in rows),seconds=time.monotonic()-t)
    print(stats)
    atomic(DEST/'inventory.json',json.dumps(dict(stats=stats,files=rows,repo=REPO,rev=REV,tree=tree_id,license=LICENSE),indent=2))


if __name__=='__main__':
    main()
