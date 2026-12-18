"""C17. Structural eligibility only. No ground-truth tactic order in the learned features."""
from collections import Counter
import concurrent.futures
from functools import partial
import json
import os
from pathlib import Path
import re
import sys

import prefix
from prefix import sha,training,dump,stopped

# Accept simple identifiers with optional explicit arguments. Avoid nested syntax.
ATOM = r"(?:[\w'₀-₉.]+)"
RULE = rf"(?:←[ \t]*)?({ATOM}(?:[ \t]+{ATOM})*)"
PAIR = re.compile(rf"\s+rw[ \t]*\[[ \t]*{RULE}[ \t]*,[ \t]*{RULE}[ \t]*[,\]]")
ORIGINAL = prefix.patch


def patch(text):
    base,candidates = ORIGINAL(text)
    if not candidates:
        return text,{}
    keep = {}
    def replace(m):
        line = int(m[1])
        found = PAIR.match(base,m.end())
        if found:
            terms = sorted(set(" ".join(t.split()) for t in found.groups()))
            if len(terms)==2:
                keep[line] = candidates[line]
                return f'trackCProbe {line} "{terms[0]}" "{terms[1]}"'+(m[2] or "")
        return ""
    code = re.sub(r"trackCProbe (\d+)(;)?",replace,base)
    return (code,keep) if keep else (text,{})


def plan(root):
    files = []
    rels = [str(p.relative_to(root)) for p in (root/"Mathlib").rglob("*.lean")]
    for rel in sorted(filter(training,rels),key=lambda r:sha("C17"+r)):
        if stopped():
            raise InterruptedError
        text = (root/rel).read_text()
        _,sites = patch(text)
        if sites:
            files.append([rel,len(sites),sha(text)])
    return files



def batch(root,out,tasks,smoke=False):
    tally = Counter()
    jobs = [(root,out,item) for item in tasks]
    print("smoke" if smoke else "main",len(jobs),sum(r[1] for r in tasks),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ["SLURM_CPUS_PER_TASK"])) as pool:
        for i,(status,rel) in enumerate(pool.map(partial(prefix.one,action_count=4),jobs),1):
            if status=="stopped":
                raise InterruptedError
            tally[status] += 1
            if smoke or i%50==0 or status!="ok":
                print(i,status,rel,flush=True)
    if smoke:
        assert tally["ok"]>=3
        checks = Counter()
        for rel,_,_ in tasks:
            for r in json.loads((out/(sha(rel)+".json")).read_text())["rows"]:
                for a in r["actions"]:
                    assert len(a["y"])==(4 if a["a"][0]=="partial" else 0)
                    checks[a["a"][0]] += 1
        assert checks["partial"]>0 and checks["error"]>0
        print("smoke statuses",checks,flush=True)
    print("DONE",tally,flush=True)


def main(root,out):
    tasks = [x for x in plan(root) if x[1]>=3]
    assert len(tasks)==1119 and sum(x[1] for x in tasks)==7974
    manifest = out/"manifest.json"
    if manifest.exists():
        assert json.loads(manifest.read_text())==tasks
    else:
        dump(manifest,tasks)
    print("C17 manifest",sha(manifest.read_text()),flush=True)
    # Dedicated collector process. Reuse the original timeout and identity checks.
    prefix.patch = patch
    try:
        batch(root,out,tasks[:4],True)
        batch(root,out,tasks[4:])
    finally:
        prefix.patch = ORIGINAL


if __name__=="__main__":
    root = Path(sys.argv[1])
    if len(sys.argv)==2:
        files = plan(root)
        print(len(files),sum(f[1] for f in files),Counter(f[1] for f in files))
    else:
        main(root,Path(sys.argv[2]).resolve())
