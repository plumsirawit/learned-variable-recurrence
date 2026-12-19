"""C08. Instrument conservative first-tactic sites in unmodified upstream train files."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

MODULE = re.compile(r"(?m)^module[ \t]*$")
HEAD = re.compile(r"(?m)^(?:@\[[^\]\n]*\][ \t]*)?(?:(?:public|protected|noncomputable|private) +)*"
                  r"(?:lemma|theorem) +([\w.'₀-₉]+)(?=[\s:({\[])")
ASSIGN = re.compile(r":=\s*by\b")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def training(rel):
    return int(hashlib.sha1(rel.encode()).hexdigest(),16)%100 < 90


def patch(code):
    head = MODULE.search(code)
    if not head or "trackCProbe" in code:
        return code, {}
    inserts = [(head.end(), "\npublic meta import TrackCProbe")]
    planned = {}
    # Require an uninterrupted header ending at its first assignment.
    for m in HEAD.finditer(code):
        if m.start()<head.end():
            continue
        j = code.find(":=",m.end(),m.end()+1600)
        if j<0:
            continue
        block = code[m.end():j]
        if any(s in block for s in ("/-", "-/", "--", '"', " by ", " =>", "\n\n")):
            continue
        if re.search(r"\n\S", block) or any(block.count(l)!=block.count(r)
                                               for l,r in ("()", "{}", "[]","⦃⦄")):
            continue
        a = ASSIGN.match(code,j)
        if not a:
            continue
        line = code.count("\n",0,m.start())+1
        token = f"trackCProbe {line}"
        suffix = code[a.end():a.end()+200]
        if re.match(r"[ \t]*\n",suffix):
            space = re.match(r"[ \t]*\n( +)\S",suffix)
            if not space:
                continue
            text = "\n"+space[1]+token
        elif re.match(r" +(?![-/ ])\S",suffix):
            text = " "+token+";"
        else:
            continue
        planned[line] = m[1]
        inserts.append((a.end(),text))
    for offset,text in reversed(inserts):
        code = code[:offset]+text+code[offset:]
    return code,planned


def plan(root, limit=1028):
    rels = [str(p.relative_to(root)) for p in (root/"Mathlib").rglob("*.lean")]
    files = []
    for rel in sorted(filter(training,rels),key=lambda s:sha("C08"+s)):
        src = (root/rel).read_text()
        _,sites = patch(src)
        if len(sites)>=8:
            files.append([rel,len(sites),sha(src)])
        if len(files)==limit:
            break
    return files


def stopped():
    return any(Path(p).exists() for p in ("STOP","PAUSE"))


def dump(path,data):
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(data,ensure_ascii=False))
    tmp.replace(path)


def one(job, *, action_count=9):
    root,out,(rel,count,digest) = job
    dest = out/(sha(rel)+".json")
    if dest.exists():
        row = json.loads(dest.read_text())
        assert row["source"]==digest and row["planned"]==count and row["file"]==rel
        return row["status"],rel
    if stopped():
        return "stopped",rel
    source = (root/rel).read_text()
    assert training(rel) and digest==sha(source)
    code,sites = patch(source)
    assert len(sites)==count
    file = out/rel
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(code)
    log = dest.with_suffix(".log")
    start = time.monotonic()
    with log.open("wb") as stream:
        try:
            rc = subprocess.run(["lean","-j1","-DElab.async=false","-DmaxHeartbeats=0",rel],
                      cwd=out,stdout=stream,stderr=subprocess.STDOUT,timeout=300).returncode
        except subprocess.TimeoutExpired:
            rc = 124
    status = "ok" if not rc else "timeout" if rc==124 else "compile"
    rows = []
    if not rc:
        rows = [json.loads(line[6:]) for line in log.read_text().splitlines() if line.startswith("PROBE ")]
        if len(rows)!=count or set(sites)!={r["line"] for r in rows}:
            status = "coverage"
        elif any(not r["name"].rstrip(")").split(".")[-1].split()[-1]==sites[r["line"]].split(".")[-1]
                 or len(r["actions"])!=action_count for r in rows):
            status = "identity"
    dump(dest,dict(file=rel,source=digest,planned=count,status=status,rc=rc,
                   seconds=time.monotonic()-start,rows=rows if status=="ok" else []))
    return status,rel


def main(root,out,mode):
    manifest = out/"manifest.json"
    if not manifest.exists():
        files = plan(root)
        assert len(files)>4
        dump(manifest,files)
    files = json.loads(manifest.read_text())
    assert mode in ("smoke","full")
    tasks = files[:4] if mode=="smoke" else files[4:]
    print(mode,len(tasks),sum(f[1] for f in tasks),sha(manifest.read_text()),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ["SLURM_CPUS_PER_TASK"])) as pool:
        jobs = [(root,out,item) for item in tasks]
        for i,(status,rel) in enumerate(pool.map(one,jobs),1):
            if status=="stopped":
                raise InterruptedError
            if i%10==0 or mode=="smoke" or status!="ok":
                print(i,status,rel,flush=True)
    print("DONE",len(tasks))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]).resolve(),sys.argv[3])
