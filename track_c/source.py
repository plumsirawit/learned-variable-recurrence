"""C01S: conservative, outcome-blind source declaration match."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from analyze import heldout, load, MENU

HEAD = re.compile(r"(?:^|\s)(?:theorem|lemma)\s+([^\s(:\[{]+)")


def heads(code):
    depth = 0
    clean = []
    for line in code.splitlines():
        i = 0
        while i<len(line):
            if not depth and line.startswith("--",i):
                break
            if line.startswith("/-",i):
                depth += 1
                i += 2
            elif depth and line.startswith("-/",i):
                depth -= 1
                i += 2
            else:
                if not depth:
                    clean.append(line[i])
                i += 1
        clean.append("\n")
    return HEAD.findall("".join(clean))


def key(module, name):
    return module,name.split(".")[-1]


def select(data, root):
    src = {}
    names = Counter(key(r["module"],r["name"]) for r in data)
    missing = 0
    for mod in sorted({r["module"] for r in data}):
        path = root / (mod.replace(".", "/")+".lean")
        if not path.exists():
            missing += 1
            continue
        for n in heads(path.read_text()):
            src.setdefault(key(mod,n),[]).append(n)
    out = []
    for r in data:
        k = key(r["module"],r["name"])
        found = src.get(k, [])
        if names[k]==len(found)==1 and ("."+r["name"]).endswith("."+found[0]):
            out.append(r)
    return out,missing


if __name__=="__main__":
    assert heads("/- /- theorem toy -/ -/\n@[simp] theorem A.test : 1=1 := rfl -- lemma bad") == ["A.test"]
    data, _ = load(sys.argv[1])
    subset, missing = select(data, Path(sys.argv[2]))
    assert subset and not missing
    with open(sys.argv[3],"w") as f:
        for r in subset:
            print("ROW",json.dumps(r),file=f)
        print("DONE",len(subset),file=f)
    for tag,path in (("imported",sys.argv[1]), ("matched",sys.argv[3])):
        rows,reduced = load(path)
        test = [r for r in reduced if heldout(r["module"])]
        print(tag,len(rows),len(reduced),len(test))
        for i,name in enumerate((*MENU,"probe")):
            print(name,Counter((r["r"]+[r["p"]])[i][0] for r in test))
