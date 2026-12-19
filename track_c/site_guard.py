"""C00P. Source-only eligibility audit. Keep the legacy scanner for exact reproduction."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from prefix import HEAD,patch,sha,training
from rewrite import patch as rewrite_patch

RISK = re.compile(r"(?<![.\w'])(let|letI|have|haveI|let_fun|let_delayed|suffices|where|do|by|match|show|obtain|if)(?![\w'])")


def flags(text,sites):
    result = {}
    for m in HEAD.finditer(text):
        line = text.count("\n",0,m.start())+1
        if line not in sites:
            continue
        end = text.index(":=",m.end())
        hits = sorted(set(RISK.findall(text[m.end():end])))
        if hits:
            result[line] = hits
    return result


def patch_safe(text):
    code,sites = patch(text)
    bad = flags(text,sites)
    if not bad:
        return code,sites
    if len(bad)==len(sites):
        return text,{}
    def remove(m):
        return "" if int(m[1] or m[2]) in bad else m[0]
    code = re.sub(r" trackCProbe (\d+);|\n +trackCProbe (\d+)",remove,code)
    return code,{i:n for i,n in sites.items() if i not in bad}


def run(root,folders,out):
    audit = {}
    for folder in folders:
        tasks = json.loads((folder/"manifest.json").read_text())
        study = folder.name.split("-")[0]
        get = rewrite_patch if study=="c17" else patch
        victims = {}
        for rel,n,digest in tasks[4:]:
            text = (root/rel).read_text()
            assert sha(text)==digest and training(rel)
            _,sites = get(text)
            assert len(sites)==n
            result = flags(text,sites)
            if result:
                victims[rel] = result
        audit[study] = victims
        print(study,len(victims),sum(map(len,victims.values())),
              Counter(t for lines in victims.values() for tags in lines.values() for t in tags),flush=True)
    out.write_text(json.dumps(audit,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]),[Path(x) for x in sys.argv[3:]],Path(sys.argv[2]))
