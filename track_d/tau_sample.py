"""Reproducible small Tau Ceti source survey. No model or Lean execution."""
import hashlib
import json
import re
import subprocess
import time

from .control import ROOT, start, atomic, blocked
from .data import sha

REV = '414f5dd11b2b211ceb58bee2c7ee1d37957de700'
REPO = 'TauCetiProject/TauCeti'
SUBJECTS = ['Combinatorics','Geometry','LinearAlgebra','Order','MeasureTheory','Topology']
OUT = ROOT/'external/tau-sample'


def get(name,url,limit):
    if blocked():
        raise SystemExit('stopped')
    path = OUT/name
    if not path.exists():
        raw = subprocess.check_output(['curl','--fail','--silent','--show-error','--proto','=https',
             '--max-time','45','--max-filesize',str(limit),url])
        if len(raw)>limit:
            raise ValueError('large response')
        path.write_bytes(raw)
    return path.read_bytes()


def tree(rev, deep=False):
    if not re.fullmatch('[0-9a-f]{40}',rev):
        raise ValueError('revision')
    url = f'https://api.github.com/repos/{REPO}/git/trees/{rev}'+('?recursive=1' if deep else '')
    info = json.loads(get(rev+'.json',url,8_000_000 if deep else 250_000))
    if info['sha']!=rev or info['truncated']:
        raise ValueError('incomplete tree')
    return {r['path']:r for r in info['tree']}


def fetch(path, item):
    if (not re.fullmatch(r'[\w./-]+',path) or '..' in path or path.startswith('/')
            or item['mode']!='100644' or item['size']>150_000):
        raise ValueError(path)
    data = get(item['sha']+'.blob',f'https://raw.githubusercontent.com/{REPO}/{REV}/{path}',150000)
    if len(data)!=item['size'] or hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=item['sha']:
        raise ValueError('integrity failure')
    return data


def main():
    start()
    OUT.mkdir(exist_ok=True)
    t = time.monotonic()
    root = tree(REV)
    modules = tree(root['TauCeti']['sha'])
    files = []
    sizes = {}
    for path in ['LICENSE','lean-toolchain','lake-manifest.json']:
        b = fetch(path,root[path])
        files.append(dict(path=path,blob=root[path]['sha'],sha256=sha(b),bytes=len(b)))
    for subject in SUBJECTS:
        items = tree(modules[subject]['sha'],True)
        valid = [x for x,r in items.items() if x.endswith('.lean') and r['mode']=='100644']
        sizes[subject] = dict(n=len(valid),bytes=sum(items[x]['size'] for x in valid))
        candidates = [x for x in valid if items[x]['size']<=150000 and
                      re.fullmatch(r'[A-Za-z0-9_./-]+',x) and
                      not re.search('(?i)putnam|bench|mini.?f2f|proofnet|imo|crypt',x)]
        for x in sorted(candidates,key=lambda x:sha((subject+'/'+x).encode()))[:3]:
            path = 'TauCeti/'+subject+'/'+x
            b = fetch(path,items[x])
            text = b.decode()
            files.append(dict(path=path,blob=items[x]['sha'],sha256=sha(b),bytes=len(b),
                              chars=len(text),headers=len(re.findall(r'(?m)^\s*(?:theorem|lemma)\s',text)),
                              flag=bool(re.search(r'(?i)\b(?:sorry|admit|axiom|unsafe|putnam|mini.?f2f|proofnet)\b',text))))
        print(subject,sizes[subject],flush=True)
    atomic(OUT/'summary.json',json.dumps(dict(revision=REV,repo=REPO,files=files,
                            directories=sizes,seconds=time.monotonic()-t),indent=2))


if __name__=='__main__':
    main()
