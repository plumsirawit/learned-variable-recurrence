"""Scenario calculator. Search numbers remain consultation assumptions."""
import json
from pathlib import Path
from math import ceil

REPORT = Path(__file__).resolve().parents[2] / "reports/track_d2/programme_c"
STAGES = (("D8-42M","R-LN-42M","R-LN-21M"), ("D4-42M","G4-42M"), ("D8-84M",))


def schedule(jobs, workers):
    finish = [0.] * workers
    for h in sorted(jobs, reverse=True):
        finish[finish.index(min(finish))] += h
    return max(finish)


def estimate(pairs=480000, padded_per_example=512, factor=1.5):
    profiles = json.loads((REPORT / "l40s.json").read_bytes())["arms"]
    # Reserve 50% more than the short warm fixture measurement for sensitivity.
    fit = {k:pairs*4*padded_per_example*factor/r["positions_s"]/3600 for k,r in profiles.items()}
    scenarios = []
    for seeds in (2,3):
        waves = []
        for index,stage in enumerate(STAGES):
            waves.append([fit[k] for k in stage]*seeds)
            fits = sum(map(sum,waves))
            n = sum(map(len,waves))
            for expansions in (8,16,32):
                search = n * 2 * 2 * expansions/8
                scenarios.append(dict(stage="ABC"[index], fits=n, searches=2*n, expansions=expansions,
                    fit_gpu_h=round(fits,2), search_gpu_h=search, with_prep_gpu_h=round(6+fits+search,2),
                    search_cpu_h=8*search, fit_wall_h={str(w):round(sum(schedule(j,w) for j in waves),2)
                                                      for w in (1,3,6)},
                    search_wall_h={str(w):ceil(2*n/w)*2*expansions/8 for w in (1,3,4)}))
    return dict(pairs=pairs, padded_per_example=padded_per_example, factor=factor,
                per_fit_gpu_h={k:round(v,3) for k,v in fit.items()}, scenarios=scenarios)


if __name__ == "__main__":
    print(json.dumps(estimate(),indent=2))
