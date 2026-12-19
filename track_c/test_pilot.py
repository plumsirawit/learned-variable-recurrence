"""No Mathlib, model or GPU needed. Use the real harness search loop with fake REPL responses."""
from collections import Counter
import json
from types import SimpleNamespace
from unittest.mock import patch

from pilot import Session, evaluate, harness
from pilot_manifest import CONFIG
from pilot_slate import build_slate, cpu_slate, memoryless, replay, sample_policy, schedules
from pilot_validate import validate
from pilot_features import bounds

m = harness(None)
assert all(m.MD.split_of(rel) == "train" and n >= 8 for rel,n,_ in json.loads(CONFIG.read_text()))
assert bounds("α\nβ", 2, 5) == ((2, 0), (2, 1))
assert [schedules(i)["c21"] for i in [10,11,40,41]] == [[3,4], [4], [4], [0]]
rows = cpu_slate("key")
assert len(rows) == 7 and rows == cpu_slate("key") and rows[-1]["duplicate_of"] is not None
policy = SimpleNamespace(sample=lambda g,k,t: [("apply bad", -1.), ("apply h", -2.), ("apply h", -3.)])
batch = sample_policy(policy, ("rel","decl"), "h : True", 4, 1.)
assert len(batch["candidates"]) == 3 and batch["requested"] == 4
plans = memoryless(batch["candidates"], "h : True", [], 2, 0)
assert plans["lexical_logp"] == [1,2] and plans["logp"] == [0,1]
assert batch["candidates"][2]["duplicate_of"] == 1

class Fake:
    n_restarts = 0
    def tactic(self, ps, tac):
        assert ps == 10 + self.n_restarts
        if tac == "skip":
            return dict(goals=["goal"], proofState=101)
        if tac == "rfl":
            return dict(proofStatus="Completed", goals=[], proofState=102)
        if tac == "assumption":
            return dict(error="not applicable")
        if tac == "grind":
            self.n_restarts += 1
            return dict(error="timeout")
        if tac == "aesop":
            return dict(proofStatus="Incomplete", goals=["next"], proofState=104)
        return dict(goals=["goal"], proofState=103)


def setup(r, rel, stage, n):
    m.PREFIX_OK.add(12)
    return {k:(10+r.n_restarts,(12,3),(13,4)) for k in (12,15)}, ["original"]

feature = dict(goal="goal", pos=(12,3), end=(13,4))
with patch.object(m,"Repl",return_value=Fake()), patch.object(m,"file_states_tx",setup), \
        patch.object(m,"verify",return_value=(False,"rejected")) as verify:
    s = Session(m,"rel",2,Counter())
    probes = []
    outcomes = [evaluate(s,12,feature,probes,row) for row in rows[:5]]
    assert [x["kind"] for x in outcomes] == ["closer","error","dup","restart","node"]
    assert not outcomes[0]["verified"] and outcomes[0]["claimed"]
    assert not outcomes[3]["observed"] and outcomes[3]["applicable"] is None
    assert len(probes)==2 and s.clocks["transactions"] == 2
    assert outcomes[4]["handle"]==11
    verify.assert_called_once_with("rel", ["original"], (12,3), (13,4), ["rfl"])
    assert evaluate(s,15,feature,probes,rows[0])["kind"] == "unavailable"
    assert evaluate(s,12,dict(feature,end=(14,5)),probes,rows[0])["kind"] == "unavailable"
    assert evaluate(s,12,feature,probes,build_slate([("sorry",None)],"test")[0])["kind"] == "filtered"
    assert replay({"test":[0,1]}, outcomes)["test"]["used"]==[0,1]
    outcomes[0]["verified"]=True
    assert replay({"test":[0,1]}, outcomes)["test"]["used"]==[0]
    assert not replay({"test":[3,4]}, outcomes)["test"]["observed"]
print("Harness-v2 integration controls, verification, epoch, fallback and occurrence checks passed")

from pilot_features import CompileError, observer_prefix

sample = "lemma α : True := by trivial\nlater\n"
tail = len(sample.splitlines()[0].encode())
span = dict(id=6, assign=16, body=19, tail=tail, direct=True)
def diagnostic(where):
    return CompileError("SPAN "+json.dumps(span)+f"\nFixture.lean:{where}:1: error: broken")
expected = {1:(6,16,19,22,0)}
assert observer_prefix(sample, expected, diagnostic(2)) == sample.splitlines()[0]+"\n"
try:
    observer_prefix(sample, expected, diagnostic(1))
except CompileError:
    pass
else:
    raise AssertionError("accepted an error inside the requested prefix")
