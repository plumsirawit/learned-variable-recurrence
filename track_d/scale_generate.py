"""Greedy residual arm on the E5 development panel."""
import json
import time
from .control import atomic, start
from .dev import predict
from .scale_panel import OUT, roots
from . import incremental


def main(calibration='calibration.json', generator=predict):
    start()
    data = json.loads((OUT/calibration).read_text())
    base = json.loads((OUT/'base/summary.json').read_text())
    rows = roots()
    selected = [i for i in range(len(rows)) if i not in base['solved']]
    incremental.OUT = OUT
    for run in data['selected']:
        path = OUT/f'{run}-greedy.json'
        if not path.exists():
            begin = time.monotonic()
            cpu = time.process_time()
            preds = generator([rows[i] for i in selected],run)
            atomic(path,json.dumps(dict(rows=preds,wall=time.monotonic()-begin,cpu=time.process_time()-cpu)))
        mapping = dict(zip(selected,json.loads(path.read_text())['rows'],strict=True))

        def proposal(row,i):
            return [(mapping[i]['tactic'],mapping[i]['tokens'])]
        incremental.stage(run,rows,selected,propose_fn=proposal,slots=1)


if __name__=='__main__':
    main()
