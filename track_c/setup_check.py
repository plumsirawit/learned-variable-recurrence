"""C00 regression against b2396a5. No production checkout or datasets."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

from audit_search import load_function

PIN = "b2396a5a28c4bb135afa7ffd77f9311c273fb3a75b616db6a81540a15021df3c"


def run(base):
    for name in ("m4_search","fail_extract"):
        (base/f"{name}.py").write_bytes(subprocess.check_output(["git","show",f"{PIN}:scripts/{name}.py"]))
    path = str(base/"m4_search.py")
    stats,ok = {},set()
    r = SimpleNamespace(n_restarts=0,tactic=lambda ps,tac:dict(proofState=ps+1,goals=["new"]))
    def build(r,fail):
        assert not ok
        ok.add(1)
        if fail or r.n_restarts==0:
            r.n_restarts += 1
            return {1:"stale"},[]
        return {1:"fresh"},[]
    setup = load_function(path,"file_states_tx",STATS=stats,PREFIX_OK=ok,time=time,file_states=build)
    search = load_function(path,"search",STATS=stats,PORTFOLIO=[],time=time)
    replay = load_function(path,"replay",STATS=stats)
    assert setup(r,False)[0]=={1:"fresh"} and stats["setup_restart"]==1 and ok=={1}
    assert "setup_s" in stats
    print("After setup",stats)
    search(r,1,"root",None,{})
    print("After search",stats)
    assert "setup_restart" not in stats and "setup_s" not in stats
    assert replay(r,lambda:1,["step"],"new")==2
    assert replay(r,lambda:1,["step"],"wrong") is None and stats["replay_mismatch"]==1
    ok.clear()
    assert setup(r,True)[0]=={} and not ok
    assert stats["setup_unavailable"]==1 and stats["setup_restart"]==2
    print("Persistent setup failure returns no handles, counter exists in memory")
    with gzip.open(base/"tree.gz","wt") as f:
        for line in (3,5):
            row = dict(file="toy",decl="same",decl_line=line,
                   nodes=[dict(id=0,parent=None,depth=0,goal="g")],
                   fails=[dict(node=0,tac="skip",msg="timeout",seq=j,logp=0.) for j in (2,1)],
                   closer=dict(parent=0,tac="rfl",logp=0.,t=.01,seq=3))
            print(json.dumps(row),file=f)
    subprocess.run([sys.executable,base/"fail_extract.py",base/"calls.gz",base/"tree.gz"],check=True)
    with gzip.open(base/"calls.gz","rt") as f:
        rows = list(map(json.loads,f))
    assert [(a["decl_line"],a["seq"],a["kind"]) for a in rows]==[
            (line,j,"closer" if j==3 else "error") for line in (3,5) for j in (1,2,3)]


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
