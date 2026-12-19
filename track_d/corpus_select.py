"""Use E7 selection and the identical calibration procedure for 38M v1."""
import json
from .capacity import ROOT, OUT, check_run
from .char_eval import calibration_rows
from .control import start,atomic
from .medium_select import score


if __name__=='__main__':
    start()
    old=json.loads((ROOT/'scale-panel/char-calibration.json').read_text())
    if 'char-T-10' not in old['selected']:
        raise ValueError('E7 configuration drift')
    for lr in (3,10):
        check_run('v1-reference',17,lr)
    records=calibration_rows()
    scores={lr:score(records,'v1-large',17,lr) for lr in (3,10)}
    report=dict(scores=scores,rate=min(scores,key=scores.get))
    atomic(OUT/'v1-selection.json',json.dumps(report,indent=2))
    print(report)
