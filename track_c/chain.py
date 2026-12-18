"""C12 collection, with the same public-train eligibility rule and a disjoint manifest."""
from collections import Counter
import concurrent.futures
from functools import partial
import json
import os
from pathlib import Path
import sys

from prefix import plan, dump, one, sha, stopped


def regression(log):
    a,b,c = sorted([json.loads(l[6:]) for l in log.read_text().splitlines() if l.startswith("PROBE ")],
                   key=lambda r:r["line"])
    assert a["actions"][7][0]=="partial" and a["k"][1][0]=="ok" and a["actions"][1][0]!="ok"
    assert b["actions"][7][0]=="ok" and b["k"] is None
    assert c["actions"][7][0]=="partial" and c["k"][1][0]!="ok"
    assert c["actions"][6][0]=="unavailable"
    print("Composed proof, direct closure, failed join and syntax controls passed",flush=True)


def batch(root,out,tasks,smoke):
    print("smoke" if smoke else "main",len(tasks),sum(t[1] for t in tasks),flush=True)
    workers = int(os.environ["SLURM_CPUS_PER_TASK"])
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [(root,out,item) for item in tasks]
        tally = Counter()
        for i,(status,rel) in enumerate(pool.map(partial(one,action_count=8),jobs),1):
            if status=="stopped":
                raise InterruptedError
            tally[status] += 1
            if i%25==0 or smoke or status!="ok":
                print(i,status,rel,flush=True)
    if smoke:
        assert tally["ok"]>=3
        parser = Counter()
        for rel,n,_ in tasks:
            rec = json.loads((out/(sha(rel)+".json")).read_text())
            for row in rec["rows"]:
                assert (row["actions"][7][0]=="partial")==(row["k"] is not None)==(row["f"] is not None)
                assert row["k"] is None or len(row["k"])==7
                parser[row["actions"][6][0]!="unavailable"] += 1
        assert sum(parser.values())>0
        print("aesop syntax present",parser[True],"absent",parser[False],flush=True)
    print("DONE",tally,flush=True)


def main(root,out,old,prior=None):
    regression(out/"reg.log")
    old_text = (old/"manifest.json").read_text()
    assert sha(old_text)=="04513b8bd82f35c3fe0e686ea21b0ad38e0dc5c29879c9ea4e0ae53e92cfffd0"
    previous = json.loads(old_text)
    assert len(previous)==1028
    if prior is not None:
        prior_text = (prior/"manifest.json").read_text()
        assert sha(prior_text)=="4fd5f348533803c94e689464a09ffad9478002f1129471742affd4399cacd379"
        previous.extend(json.loads(prior_text))
        assert len(previous)==2056
    files = plan(root,len(previous)+1028)
    assert previous==files[:len(previous)]
    tasks = files[len(previous):]
    assert len(tasks)>4 and len({r[0] for r in files})==len(files)
    manifest = out/"manifest.json"
    if manifest.exists():
        assert json.loads(manifest.read_text())==tasks
    else:
        dump(manifest,tasks)
    print("C14 manifest" if prior else "C12 manifest",sha(manifest.read_text()),flush=True)
    batch(root,out,tasks[:4],True)
    if stopped():
        raise InterruptedError
    batch(root,out,tasks[4:],False)


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
