"""Tests for conservative instrumentation and proof checking."""
import json
from pathlib import Path
import sys
from prefix import patch,training


def test():
    src = """module
public import A
theorem unchanged (x : Nat) : x = x := rfl
@[simp] lemma ok
    (x : Nat) : x = x := by
  rfl
private theorem inline : True := by trivial
lemma wrong (p : Prop := by trivial) : True := by trivial
theorem term : True := (by trivial)
"""
    patched,sites = patch(src)
    assert sites=={4:"ok",7:"inline"}
    assert "by\n  trackCProbe 4\n  rfl" in patched
    assert "by trackCProbe 7; trivial" in patched
    assert patch(patched)==(patched,{})
    assert patch(src[7:])[1]=={}
    assert any(not training(f"Mathlib/{i}.lean") for i in range(100))


def regression(path):
    data = [json.loads(l[6:]) for l in Path(path).read_text().splitlines() if l.startswith("PROBE ")]
    assert len(data)==5
    a,b,c,d,e = sorted(data,key=lambda row:row["line"])
    assert a["actions"][0][0]==b["actions"][1][0]==c["actions"][3][0]==d["actions"][1][0]=="ok"
    assert e["actions"][1][0]!="ok" and "n:2" in e["x"]
    assert all(len(r["actions"])==9 for r in data)


if __name__=="__main__":
    test()
    if len(sys.argv)>1:
        regression(sys.argv[1])
