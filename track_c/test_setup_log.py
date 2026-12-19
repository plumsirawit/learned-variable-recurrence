"""Check accepted per-file logging with the same isolated upstream extraction as C00."""
import io
import json
from pathlib import Path
import subprocess
import tempfile
import time
from types import SimpleNamespace
from audit_search import load_function

PIN = "b692988429d95f5b3768f9253d1a6b4107187fadd3bd69c7cb2f4be893bedf19"


def run(path):
    log = io.StringIO()
    prefix = set()
    r = SimpleNamespace(n_restarts=0)
    stats = {}
    def build(repl,rel):
        prefix.clear()
        prefix.add(4)
        if rel=="broken":
            raise RuntimeError("missing header")
        if rel=="timeout" or (rel=="retry" and not repl.n_restarts):
            repl.n_restarts += 1
            return {4:"stale"},[]
        return {4:"fresh"},[]

    setup = load_function(path,"file_states_tx",time=time,json=json,SETUP_F=log,PREFIX_OK=prefix,file_states=build)
    search = load_function(path,"search",time=time,STATS=stats,PORTFOLIO=[])
    assert setup(r,"retry","initial",2)[0]=={4:"fresh"}
    search(r,4,"root",None,{})
    assert setup(r,"timeout","between",3)[0]=={} and not prefix
    try:
        setup(r,"broken","within",1)
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected builder exception")
    a,b,c = map(json.loads,log.getvalue().splitlines())
    assert [a["stage"],b["stage"],c["stage"]]==["initial","between","within"]
    assert [a["status"],b["status"],c["status"]]==["ok","unavailable","error"]
    assert [a["attempts"],b["attempts"],c["attempts"]]==[2,2,1]
    assert [a["handles"],b["handles"],c["handles"]]==[1,0,0]
    assert [a["prefix"],b["prefix"],c["prefix"]]==[1,0,0]
    assert [a["epoch_changes"],b["epoch_changes"],c["epoch_changes"]]==[1,2,0]
    assert [a["selected"],b["selected"],c["selected"]]==[2,3,1]
    assert "missing header" in c["error"] and all(x["s"]>=0 for x in (a,b,c))


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"m4_search.py"
    path.write_bytes(subprocess.check_output(["git","show",f"{PIN}:scripts/m4_search.py"]))
    run(str(path))
