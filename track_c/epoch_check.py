"""C00 follow-up. Test the actual upstream prefix builder on a restart during construction."""
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from audit_search import load_function

PIN = "1fc45e44242cfbea65481e22567c10106670c315d9507c2242422a0d28c01594"


class Restart:
    def __init__(self,reset):
        self.n_restarts = 0
        self.reset = reset
        self.calls = 0

    def _send(self,msg,timeout):
        self.calls += 1
        if self.reset==self.calls:
            self.n_restarts += 1
            return {"error":"timeout"}
        if self.n_restarts and "env" in msg:
            return {"error":"unknown environment"}
        if msg["cmd"].endswith("sorry"):
            return {"sorries":[{"proofState":100+self.calls}]}
        return {"env":self.calls}


def run():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name in ("m4_search","fail_extract"):
            (base/f"{name}.py").write_bytes(subprocess.check_output(["git","show",f"{PIN}:scripts/{name}.py"]))
        ok = set()
        prefix = load_function(str(base/"m4_search.py"),"prefix_states",PREFIX_OK=ok,re=re)
        src = ["import Lean","","theorem a : True := by trivial","","theorem b : True := by trivial"]
        top = {line:(line,(line,src[line-1].index("trivial")),(line,len(src[line-1]))) for line in (3,5)}
        normal = prefix(Restart(None),src,top)
        assert set(ok)=={3,5} and [a[0] for a in normal.values()]==[102,104]
        r = Restart(4)
        bad = prefix(r,src,top)
        assert r.n_restarts==1 and ok=={3}
        assert [a[0] for a in bad.values()]==[102,5]
        print("Header timeout invalidates both an earlier prefix id and a fallback id",r.n_restarts,ok)

        with gzip.open(base/"tree.gz","wt") as f:
            for line in (3,5):
                row = dict(file="toy",decl="same",decl_line=line,
                      nodes=[dict(id=0,parent=None,depth=0,goal="g")],
                      closer=dict(parent=0,tac="rfl",logp=0.,t=.01,seq=1))
                print(json.dumps(row),file=f)
        subprocess.run([sys.executable,base/"fail_extract.py",base/"calls.gz",base/"tree.gz"],check=True)
        with gzip.open(base/"calls.gz","rt") as f:
            a,b = map(json.loads,f)
        assert a==b and "decl_line" not in a
        print("Two distinct input line numbers produced identical extracted records")


if __name__=="__main__":
    run()
