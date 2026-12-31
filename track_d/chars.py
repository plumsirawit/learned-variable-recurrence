"""Train-only character tokens with a lossless UTF-8 fallback."""
from collections import Counter
import json
from .control import ROOT, start, atomic
from .data import sha
from .train import SEP, END


class Alphabet:
    def __init__(self, symbols):
        self.symbols = symbols
        self.table = {c:[259+i] for i,c in enumerate(symbols)}
        self.size = 259+len(symbols)

    def encode(self,text):
        ids = []
        for c in text:
            if c.isascii():
                ids.append(ord(c))
            elif c in self.table:
                ids.extend(self.table[c])
            else:
                ids.extend(c.encode())
        return ids

    def decode(self,ids):
        buf = bytearray()
        for t in ids:
            if t<256:
                buf.append(t)
            elif 259<=t<self.size:
                buf.extend(self.symbols[t-259].encode())
            else:
                raise ValueError('unexpected special token')
        return buf.decode()

    def example(self,g,a):
        p = self.encode(g)[-384:]+[SEP]
        t = self.encode(a)
        if len(t)>127:
            return None
        return p+t,[-100]*(len(p)-1)+t+[END]


def corpus():
    raw = (ROOT/'pairs.json').read_bytes()
    if sha(raw)!=json.loads((ROOT/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('training set drift')
    rows = json.loads(raw)
    c = Counter(x for g,a in rows for x in g+a if not x.isascii())
    alphabet = Alphabet(''.join(sorted(x for x in c if c[x]>=5)))
    return alphabet,[xy for g,a in rows if (xy:=alphabet.example(g,a))]


def read():
    return Alphabet(json.loads((ROOT/'alphabet.json').read_text())['symbols'])


if __name__=='__main__':
    start()
    alphabet,rows = corpus()
    stats = dict(size=alphabet.size,eligible=len(rows),positions=sum(len(x) for x,y in rows),
                 targets=sum(sum(t!=-100 for t in y) for x,y in rows),
                 alphabet_sha256=sha(alphabet.symbols.encode()))
    atomic(ROOT/'alphabet.json',json.dumps(dict(stats,symbols=alphabet.symbols)))
    print(json.dumps(stats,indent=2))
