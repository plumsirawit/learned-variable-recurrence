"""Trusted synthetic commands. Fail closed on unintended reads or writes."""

import json
import subprocess
from pathlib import Path

assert not Path("/home").exists() and not Path("/input").exists()
assert not Path("/math.git").exists() and not Path("/candidates").exists()
assert len(Path("/key").read_bytes()) == 32
Path("modules").write_text("Mathlib.Data.Nat.Basic\n")
p = subprocess.run(["/build/Types"], stdout=subprocess.PIPE, check=True)
rows = list(map(json.loads, p.stdout.splitlines()))
assert rows[-1] == [len(rows) - 1, 1, 1] and len(rows) > 1
cases = [
    "theorem sample (x : Nat) : x = x := by rfl",
    "lemma sample (x : Nat) : x = x := by exact rfl",
    "def secret : Nat := 42\n/- theorem unused : False := sorry -/\ntheorem check : True := by trivial",
    "theorem nested (x : Nat := 0) : x = x := by rfl",
]
p = subprocess.run(
    ["/build/Surface"],
    input="".join(json.dumps(s) + "\n" for s in cases),
    stdout=subprocess.PIPE,
    text=True,
    check=True,
)
got = list(map(json.loads, p.stdout.splitlines()))
print(got)
assert (
    len(got) == 4
    and got[0] == got[1]
    and got[0][1] == [["(", "x", ":", "Nat", ")", ":", "x", "=", "x"]]
)
assert got[2][1] == [[":", "True"]] and got[3][1][0][-3:] == ["x", "=", "x"]
Path("receipt.json").write_text(json.dumps(dict(cases=4, modules=1)))
