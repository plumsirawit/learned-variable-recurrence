"""How much identifier spelling is supplied by a longer goal suffix?"""
from collections import Counter
import json
from lvr.leanlex import lex
from .control import ROOT, start, blocked


def ids(s):
    return [v for k,v in lex(s) if k=='ID']


def main():
    start()
    result = Counter()
    rows = json.loads((ROOT/'pairs.json').read_bytes())
    for i,(s,t) in enumerate(rows):
        if i%2048==0 and blocked():
            return
        if len(t.encode())>63:
            continue
        result['pairs']+=1
        targets = ids(t)[1:]  # Remove first identifier, typically the tactic head.
        result['arguments']+=len(targets)
        for window in [64,192,704,0]:
            suffix = s.encode()[-window:].decode(errors='ignore')
            visible = set(ids(suffix))
            result[f'full_{window}']+=int(suffix==s)
            result[f'hits_{window}']+=sum(word in visible for word in targets)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
