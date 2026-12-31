"""Aggregate-only capacity scenarios. Never predict individual exclusions."""
import csv
from decimal import Decimal
import json
import math
from .cpu_budget import LEDGER, require


def forecast():
    records = list(csv.DictReader(LEDGER.read_text().splitlines(), delimiter="\t"))
    jobs = ("screen87", "native87n", "native87g", "replay88na", "replay88nb",
            "replay88ga", "replay88gb", "owner91n", "owner91g", "closure92")
    costs = {}
    for job in jobs:
        row, = [x for x in records if x["job"] == job and x["result"].startswith("completed")]
        costs[job] = int(Decimal(row["cpu_s"]))
    failures = sum(int(x["cpu_s"]) for x in records if x["job"] in jobs and x["result"].startswith("failed"))
    require(failures == 672 and sum(costs.values()) == 12165)
    rates = []
    for target in (100000, 500000, 1000000, 2000000, 8300000):
        # Historical shared proof + LM vocabulary, and screening33 observed owner yield.
        identities = target * 16393 / 2087023
        factor = identities / 667
        cores = factor * sum(costs.values()) / 3600
        rates.append(dict(target=target, identities=math.ceil(identities),
                         proposals=math.ceil(factor * 6797), core_equivalents=round(cores, 2),
                         core_s_per_k_limit=round(28800000 / target, 3),
                         half_pass_core_equivalents=round(cores * 2, 2)))
    return dict(projection_only=True, observed_new=0, prior_cpu_s=costs, prior_failed_cpu_s=failures,
                scenario=rates)


if __name__ == "__main__":
    print(json.dumps(forecast(), sort_keys=True, indent=2))
