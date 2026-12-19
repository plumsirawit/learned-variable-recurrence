"""C21. Three separate live arms with common independent prefix validation."""
from collections import Counter
import concurrent.futures
from functools import partial
from itertools import permutations
import json
import os
from pathlib import Path
import sys

from gate import launch,substitute
from inventory import remaining
from prefix import patch,sha,training,stopped,dump

TACTICS = ("rfl","assumption","omega","grind","simp_all","solve_by_elim","aesop","simp")
ARMS = ("census","aesop","route")
ORDERS = list(permutations(ARMS))


def schedule(n):
    return [3,6] if n<=10 else [6] if n<=40 else [0]


def proof(text,line,action):
    base = substitute(text,line,0)
    assert base.endswith("by rfl\n")
    return base[:-4]+TACTICS[action]+"\n"


def valid(rows,sites,arm):
    if len(rows)!=len(sites) or {r["line"] for r in rows}!=set(sites):
        return False
    for r in rows:
        if r["name"].rstrip(")").split(".")[-1].split()[-1]!=sites[r["line"]].split(".")[-1]:
            return False
        assert r["arm"]==arm
        expected = schedule(r["count"][0]) if arm=="route" else list(range(8)) if arm=="census" else [6]
        assert r["ids"]==expected
        wins = [i for i,t in enumerate(r["actions"]) if t[0]=="ok"]
        if arm=="census":
            assert len(r["actions"])==8
        else:
            assert len(r["actions"])==(wins[0]+1 if wins else len(expected))
    return True


def one(item,root,out):
    if stopped():
        raise InterruptedError
    i,(rel,n,digest) = item
    text = (root/rel).read_text()
    assert sha(text)==digest and training(rel)
    target = out/(sha(rel)+".json")
    if target.exists():
        r = json.loads(target.read_text())
        assert r["source"]==digest and r["index"]==i
        return r["status"],rel
    code,sites = patch(text)
    assert len(sites)==n
    row = dict(source=digest,index=i,file=rel,status="ok",clean={})
    claimed = set()
    for arm in ORDERS[i%6]:
        log = target.with_suffix("."+arm+".log")
        rc,s = launch(out,rel,code,log,arm)
        rows = [] if rc else sorted((json.loads(l[6:]) for l in log.read_text().splitlines()
                                    if l.startswith("PROBE ")),key=lambda r:r["line"])
        row[arm] = dict(seconds=s,rc=rc,rows=rows)
        if rc or not valid(rows,sites,arm):
            row["status"] = "timeout" if rc==124 else "compile" if rc else "coverage"
        for r in rows:
            for idx,a in zip(r["ids"],r["actions"]):
                if a[0]=="ok":
                    claimed.add((r["line"],idx))
    if row["status"]=="ok":
        for triple in zip(*(row[k]["rows"] for k in ARMS),strict=True):
            if len({(r["name"],r["line"],r["type"]) for r in triple})!=1:
                row["status"]="identity"
    if row["status"]=="ok":
        for line,idx in sorted(claimed):
            if stopped():
                raise InterruptedError
            key = f"{line}-{idx}"
            row["clean"][key] = launch(out/"clean",rel,proof(text,line,idx),
                                       target.with_suffix("."+key+".log"),"clean")
    dump(target,row)
    return row["status"],rel


def batch(root,out,items,smoke):
    print("smoke" if smoke else "main",len(items),sum(t[1] for t in items),flush=True)
    tally = Counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ["SLURM_CPUS_PER_TASK"])) as pool:
        for i,(status,rel) in enumerate(pool.map(partial(one,root=root,out=out),enumerate(items)),1):
            if smoke or i%50==0 or status!="ok":
                print(i,status,rel,flush=True)
            tally[status] += 1
    print("DONE",tally,flush=True)
    if smoke:
        assert tally["ok"]>=3


def main(root,out,used):
    population = remaining(root,used)
    assert len(population)==2041 and sum(p[1] for p in population)==5050
    files = population[:1540]
    manifest = out/"manifest.json"
    if manifest.exists():
        assert json.loads(manifest.read_text())==files
    else:
        dump(manifest,files)
    print("C21 manifest",sha(manifest.read_text()),flush=True)
    batch(root,out,files[:4],True)
    batch(root,out,files[4:],False)


if __name__=="__main__":
    main(*(Path(a) for a in sys.argv[1:]))
