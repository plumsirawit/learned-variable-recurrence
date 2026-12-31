"""No allocation. Forecast a future single reference fit under explicit assumptions."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import json
from pathlib import Path

from track_d.model import Config, parameter_count

ROOT = Path(__file__).resolve().parents[1]/'reports/track_d2/evidence'


def plan():
    n = parameter_count(Config(16384, 768, 12, 16, 2048, 2048))
    small = parameter_count(Config(16384, 512, 8, 12, 1376, 2048))
    large = parameter_count(Config(16384, 2048, 16, 20, 5376, 4096))
    proof = json.loads((ROOT/'selection.json').read_text())['tokens']
    library = json.loads((ROOT/'library.json').read_text())['content']
    rows = list(map(json.loads, (ROOT/'gpu.jsonl').read_text().splitlines()))
    ddp = min(r['steady_tps'] for r in rows if r.get('name') == 'ddp-2048')
    order = json.loads((ROOT/'recovery_ordered.jsonl').read_text().splitlines()[0])['steady_tps']
    dense = 20480*98304
    pretrain = dict(paper=dense-4*library, library=4*library)
    assert pretrain['paper'] < proof
    result = dict(parameters=n, future_1b=large, dense=dense, exposures=pretrain,
                  paper_margin=proof-pretrain['paper'], train_state_gib=n*16/2**30,
                  resume_gib=n*12/2**30, costs={})
    for key, measured in [('fast', ddp), ('ordered', order), ('ordered_half', order/2)]:
        rate = measured*small/n
        hours = (dense+50000000)/rate/3600
        result['costs'][key] = dict(tokens_s=round(rate), wall_h=round(hours, 2),
                                    gpu_h_with_30pct=round(3*1.3*hours, 2))
    return result


if __name__ == '__main__':
    print(json.dumps(plan(), indent=2))
