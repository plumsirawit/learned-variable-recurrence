"""D1-E7 calibration and goal-aligned retrieval support. All decoding is local."""
import gzip
import json
import torch
from .control import ROOT, SHARED, start, blocked, atomic
from .chars import read
from .data import sha
from .dev import panel
from .train import PAD, SEP, END
from .scale_eval import load, nll, ranking
from .scale_generate import main as greedy
from .scale_panel import roots, OUT


def calibration_rows():
    alphabet = read()
    refs = {(r['file'],r['decl_line']):r for line in gzip.open(SHARED/'mathlib_ds/dev.jsonl.gz')
            if (r:=json.loads(line))['first']}
    records = []
    for r,_ in panel(800)[288:]:
        ref = refs[r['file'],r['decl_line']]
        if ref['goal']!=r['goal']:
            raise ValueError('bad reference')
        if len(ref['tactic'].encode())<=63:
            records.append(alphabet.example(r['goal'],ref['tactic']))
    if len(records)!=362:
        raise ValueError('target drift')
    return records


def calibration(arms=('T','J'),family='char'):
    records = calibration_rows()
    scores = {}
    for arm in arms:
        for rate in (3,10):
            name = f'{family}-{arm}-{rate}'
            meta = json.loads((ROOT/name/'summary.json').read_text())
            if meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()):
                raise ValueError('wrong alphabet')
            model = load(name)
            total = count = 0
            for i in range(0,len(records),16):
                if blocked():
                    raise SystemExit('paused')
                losses,n = nll(model,records[i:i+16])
                total += float(losses.sum())
                count += n
            scores[name] = total/count
    selected = [min((f'{family}-{arm}-{lr}' for lr in (3,10)),key=scores.get) for arm in arms]
    report = dict(scores=scores,selected=selected,targets=count)
    atomic(OUT/f'{family}-calibration.json',json.dumps(report,indent=2))
    print(report)
    return selected


@torch.inference_mode()
def predict(rows,run):
    alphabet = read()
    model = load(run)
    results = []
    for row,_ in rows:
        if blocked():
            raise SystemExit('paused')
        prompt = alphabet.encode(row['goal'])[-384:]+[SEP]
        answer = []
        text = ''
        for i in range(128):
            nxt = int(model(torch.tensor([prompt+answer]),last=True).argmax(-1))
            if nxt in (PAD,SEP,END):
                if nxt==END:
                    try:
                        text = alphabet.decode(answer)
                    except UnicodeDecodeError:
                        pass
                break
            answer.append(nxt)
        results.append(dict(tactic=text,tokens=i+1))
    return results


if __name__=='__main__':
    start()
    selected = calibration()
    ranking(roots(),selected,'char-ranking.json',read())
    greedy('char-calibration.json',generator=predict)
