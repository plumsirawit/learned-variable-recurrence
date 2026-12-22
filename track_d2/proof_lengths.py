"""Aggregate answer budgets on pre-holdout pack rows. No generation or scoring."""

from collections import Counter, defaultdict
import json
from . import scale_store as store, shards, supply_live
from .shards import require

BUDGETS = (128, 256, 512, 1024)


def account(counts, size, start):
    # The generation allowance includes EOS. Training shifts by one position.
    require(2 < start < size - 1)
    labels = size - start
    counts.update(records=1, labels=labels, over_2048_context=int(size - 1 > 2048))
    for limit in BUDGETS:
        counts[f"over_{limit}"] += int(labels > limit)
        counts[f"labels_in_over_{limit}"] += labels if labels > limit else 0


def inspect(root):
    store.guard()
    pin = supply_live.SNAPSHOT
    require(store.sha(root / pin) == pin)
    doc = supply_live.load(root / pin)
    require(
        doc["parents"]
        == [store.screened_verify.CURRENT, *(v["pin"] for v in store.OFFERS.values())]
    )
    groups = ["direct"]
    for i, name in enumerate(store.OFFERS, 1):
        if i < 29:  # First 14 paired grants are the pre-wave baseline.
            groups.append("prior_e")
        elif name in ("parnumbers0", "parrings1", "parlinear0", "parlinear1"):
            groups.append("parallel_mathlib")
        elif name == "horizlane1":
            groups.append("horizontal_mathlib")
        elif name == "frontorder0":
            groups.append("order_theory")
        elif name == "extralane5":
            groups.append("extra_distribution")
        elif name in ("mida", "midb"):
            groups.append("nested_mathlib")
        elif name == "bhptrecovery":
            groups.append("bhpt_recovery")
        elif name == "infinitarynative":
            groups.append("external_combinatorics")
        elif name in ("differentialbreadth", "differentialnative", "differentialscale", "differentialvolume",
                      "privaterecovergeometrynative", "privaterecovergeometryscale", "privaterecovergeometryvolume"):
            groups.append("external_geometry")
        elif name in ("classfieldclean", "classfieldpartial", "privaterecoverclassfieldpartial", "classfieldvolume"):
            groups.append("external_classfield")
        elif name == "mathfinvolume":
            groups.append("external_finance")
        elif name in ("mathecon", "mateconvolume", "nestedmathecon", "nested2mathecon"):
            groups.append("external_economics")
        elif name.startswith(("jamesvolume", "nested")) or name == "tautfinal":
            groups.append("external_nested")
        elif name in ("tautexp", "tautvolume", "bhptscalebhpt"):
            groups.append("external_volume")
        elif name.startswith("james") or name == "tautology":
            groups.append("external_released")
        elif name.startswith("distlong"):
            groups.append("long_lean")
        else:
            groups.append("mathlib_wave")
    parents = [parent for parent, role, _, _ in doc["chunks"] if role == "whole"]
    counts = defaultdict(Counter)
    index = 0
    for cursor, raw, start in shards.read(root, pin, "whole"):
        group = groups[parents[index]]
        account(counts[group], len(raw) // 2, start)
        account(counts["all"], len(raw) // 2, start)
        index = cursor[4]
    require(index == len(parents))
    for key in ("records", "labels"):
        require(
            counts["all"][key] == sum(row.get("whole", {}).get(key, 0) for row in doc["totals"])
        )
    store.guard()
    return dict(
        snapshot=pin,
        groups=counts,
        eos_in_budget=True,
        pre_holdout=True,
        training=False,
        scoring=False,
        release=False,
    )


if __name__ == "__main__":
    store.verified()
    result = inspect(store.ROOT / store.STAGED)
    require(result == inspect(store.ROOT / store.FRESH))
    print(json.dumps(result, sort_keys=True, indent=2))
