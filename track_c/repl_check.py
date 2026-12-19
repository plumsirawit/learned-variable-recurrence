"""Exercise the upstream 1fc45e4 C00 functional fixture in a temporary release tree."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time

REL = "Mathlib/Data/Finset/Union.lean"
LINES = (113,229,245,255)
CASES = {"control":(True,["grind","skip"]), "unguarded":(False,["grind","sleep 20000"]),
         "guarded":(True,["grind","sleep 20000"]), "replay":(True,["grind","skip","sleep 20000"])}


def adapt(base):
    # Adapt only machine paths and the Lake launcher. Use exact LEAN_PATH from
    # the release. Keep search, extraction, restart and verification logic.
    repo = base/"driver"
    bridge = repo/"lvr/lean_repl.py"
    src = bridge.read_text()
    src = src[:src.index("LEAN = ")] + f'LEAN = {str(base)!r}\nENV = dict(os.environ)\n\n' + src[src.index("class Repl:"):]
    assert src.count('"lake", "env", ')==1
    bridge.write_text(src.replace('"lake", "env", ', '').replace('f"{LEAN}/prover"','f"{LEAN}/mathlib4"'))
    path = repo/"scripts/m4_search.py"
    src = path.read_text()
    assert src.count('["lake", "env", "lean", fn]')==1
    src = src.replace('["lake", "env", "lean", fn]','["lean", fn]')
    src = src.replace('dir="/tmp/lvr-spongn"',f'dir={str(base)!r}')
    src = src.replace('f"{LEAN}/prover"','f"{LEAN}/mathlib4"')
    src = src.replace('MATHLIB = TM.MATHLIB','MATHLIB = Path(LEAN) / "mathlib4"')
    path.write_text(src)
    return path


def fixture(base,path):
    # The portfolio does not read the goal except for duplicate detection.
    # Recover actual first goals from the file, restricted to the four published lines.
    sys.path.insert(0,str(path.parent))
    sys.path.insert(0,str(path.parents[1]))
    import trace_mathlib as tm
    src = base/"mathlib4"/REL
    idx = tm.decl_index(src.read_text().splitlines())
    p = subprocess.run([base/"repl/.lake/build/bin/repl"],cwd=base/"mathlib4",
          input=json.dumps({"path":str(src),"allTactics":True})+"\n\n",
          capture_output=True,text=True,check=True,timeout=300)
    result = json.loads(p.stdout.strip().split("\n\n")[0])
    records = {}
    for item in result["tactics"]:
        _,name,line = idx[item["pos"]["line"]]
        if line in LINES and line not in records:
            records[line] = dict(file=REL,decl=name,decl_line=line,goal=item["goals"])
    assert set(records)==set(LINES)
    return [records[k] for k in LINES]


def case(base,path,records,name):
    out = base/name
    out.mkdir()
    guarded,extra = CASES[name]
    thms = out/"thms.jsonl"
    with thms.open("w") as f:
        for row in records:
            # Distinct root display deliberately forces a pre-timeout child from skip.
            if name=="replay" and row["decl_line"]==113:
                row = dict(row,goal="C00 diagnostic root")
            print(json.dumps(row),file=f)
    sp = dict(track="full",extra=extra,states="prefix",thms=str(thms),files=1,
              seed=0,max_exp=32,max_s=120,tac_timeout=3,restart_guard=guarded,
              dump=True,log_fail=True,out=str(out))
    start = time.monotonic()
    subprocess.run([sys.executable,path,json.dumps(sp)],check=True)
    subprocess.run([sys.executable,path.parent/"fail_extract.py",out/"calls.gz",out/"trees_0.jsonl.gz"],check=True)
    with gzip.open(out/"calls.gz","rt") as f:
        calls = [json.loads(line) for line in f]
    results = {}
    for line in (out/"results_0.jsonl").read_text().splitlines():
        r = json.loads(line)
        key = r["decl_line"]
        # 1fc45e4 omits decl_line in the extractor. These four names alone are unique.
        assert len({q["decl"] for q in records})==len(records)
        items = [c for c in calls if c["file"]==REL and c["decl"]==r["decl"]]
        assert sorted(c["seq"] for c in items)==list(range(1,r["stats"]["run"]+1))
        assert all("kind" in c or c["ok"] is False for c in items)
        assert sum(c.get("kind")=="closer" for c in items)==int(r["solved"])
        results[key] = dict(verified=r.get("verified",False),prefix=r["prefix"],stats=r["stats"],
                            seconds=r["s"],extracted=len(items),
                            missing_kind=sum("kind" not in c for c in items),
                            timeouts=[c["tac"] for c in items if c.get("msg")=="timeout"])
    assert set(results)==set(LINES)
    return dict(elapsed=time.monotonic()-start,rows=results,missing_lines=sum("decl_line" not in c for c in calls))


def run(base,dest):
    path = adapt(base)
    records = fixture(base,path)
    report = {}
    for name in CASES:
        if any(Path(k).exists() for k in ("STOP","PAUSE")):
            raise InterruptedError
        report[name] = case(base,path,records,name)
        dest.write_text(json.dumps(report,indent=2)+"\n")
        print(name,[r["verified"] for r in report[name]["rows"].values()],flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
