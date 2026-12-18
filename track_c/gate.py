"""C19. Paired Lean processes, fresh prefix verification and workload-level bootstrap."""
from collections import Counter
import concurrent.futures
from functools import partial
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter


from prefix import HEAD,ASSIGN,dump,patch,sha,stopped,training
from rewrite import patch as rewrite_patch


def plan(root):
    files = []
    rels = [str(p.relative_to(root)) for p in (root/"Mathlib").rglob("*.lean")]
    for rel in sorted(filter(training,rels),key=lambda r:sha("C19"+r)):
        text = (root/rel).read_text()
        n = len(patch(text)[1])
        if 4<=n<=7 and len(rewrite_patch(text)[1])<3:
            files.append([rel,n,sha(text)])
        if len(files)==1028:
            break
    return files


def substitute(text,line,action):
    i = sum(map(len,text.splitlines(keepends=True)[:line-1]))
    m = HEAD.match(text,i)
    assert m
    j = text.index(":=",m.end())
    stop = ASSIGN.match(text,j).end()
    return text[:stop]+" "+["rfl","assumption","grind"][action]+"\n"


def launch(folder,rel,text,log,arm):
    file = folder/rel
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(text)
    env = dict(os.environ,C19_GATE=arm)
    command = ["lean","-j1","-DElab.async=false"]
    if arm=="clean":
        env["LEAN_PATH"] = os.environ["C19_CLEAN"]
        assert "trackCProbe" not in text
    else:
        command.append("-DmaxHeartbeats=0")
    t = perf_counter()
    with log.open("wb") as f:
        try:
            rc = subprocess.run(command+[rel],cwd=folder,stdout=f,stderr=subprocess.STDOUT,
                                env=env,timeout=300).returncode
        except subprocess.TimeoutExpired:
            rc = 124
    return rc,perf_counter()-t


def valid(rows,sites,gate):
    if len(rows)!=len(sites) or {r["line"] for r in rows}!=set(sites):
        return False
    for r in rows:
        name = r["name"].rstrip(")").split(".")[-1].split()[-1]
        if name!=sites[r["line"]].split(".")[-1]:
            return False
        actions = r["actions"]
        assert r["gated"]==gate
        hits = [i for i,a in enumerate(actions) if a[0]=="ok"]
        assert hits==([] if r["solved"] is None else [r["solved"]])
        if r["solved"] in (0,1):
            assert len(actions)==r["solved"]+1 and r["count"] is None
        else:
            assert bool(r["count"])==gate
            assert len(actions)==(2 if gate and r["count"][0]>40 else 3)
    return True


def one(item,root,out):
    if stopped():
        raise InterruptedError
    index,(rel,n,digest) = item
    text = (root/rel).read_text()
    assert sha(text)==digest and training(rel)
    target = out/(sha(rel)+".json")
    if target.exists():
        r = json.loads(target.read_text())
        assert r["source"]==digest and r["index"]==index
        return r
    code,sites = patch(text)
    assert len(sites)==n
    record = dict(source=digest,index=index,file=rel,status="ok",clean={})
    keys = ["always","count"]
    claimed = set()
    for arm in keys[::(-1 if index%2 else 1)]:
        log = target.with_suffix("."+arm+".log")
        rc,elapsed = launch(out,rel,code,log,arm)
        rows = [] if rc else sorted((json.loads(l[6:]) for l in log.read_text().splitlines()
                                   if l.startswith("PROBE ")),key=lambda r:r["line"])
        record[arm] = dict(seconds=elapsed,rc=rc,rows=rows)
        if rc or not valid(rows,sites,arm=="count"):
            record["status"] = "timeout" if rc==124 else "compile" if rc else "coverage"
        for r in rows:
            if r["solved"] is not None:
                claimed.add((r["line"],r["solved"]))
    if record["status"]=="ok":
        if any((a["name"],a["type"])!=(c["name"],c["type"]) for a,c in
               zip(record["always"]["rows"],record["count"]["rows"])):
            record["status"] = "identity"
    if record["status"]=="ok":
        for line,a in sorted(claimed):
            key = f"{line}-{a}"
            rc,elapsed = launch(out/"clean",rel,substitute(text,line,a),
                                target.with_suffix("."+key+".log"),"clean")
            record["clean"][key] = [rc,elapsed]
    dump(target,record)
    return record


def batch(root,out,items,smoke):
    print("smoke" if smoke else "main",len(items),sum(t[1] for t in items),flush=True)
    done = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ["SLURM_CPUS_PER_TASK"])) as pool:
        for i,r in enumerate(pool.map(partial(one,root=root,out=out),enumerate(items)),1):
            if smoke or i%50==0 or r["status"]!="ok":
                print(i,r["status"],r["file"],flush=True)
            done.append(r)
    print("DONE",Counter(r["status"] for r in done),flush=True)
    if smoke:
        assert sum(r["status"]=="ok" for r in done)>=3
        assert not any(v[0] for r in done for v in r["clean"].values())
    return done


def main(root,out):
    files = plan(root)
    assert len(files)>4
    manifest = out/"manifest.json"
    if manifest.exists():
        assert json.loads(manifest.read_text())==files
    else:
        dump(manifest,files)
    print("C19 manifest",sha(manifest.read_text()),flush=True)
    batch(root,out,files[:4],True)
    batch(root,out,files[4:],False)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
