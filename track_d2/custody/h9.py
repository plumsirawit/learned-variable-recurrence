"""Fixed aggregate referral review, inside custody only. No per-record exports."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, "/app")
from features import file_hash, finish, h
from compare import dispositions


def check(ok):
    if not ok:
        raise ValueError("custody mismatch")


def load(root, name):
    return json.loads((root / name).read_bytes())


def checked(root, receipt, name):
    path = root / name
    check(file_hash(path) == receipt["files"][name])
    return path.open("rb")


def audit():
    check(not any(Path(p).exists() for p in ["/key", "/input", "/home", "/offer", "/math.git"]))
    base = load(Path("/prepare"), "receipt.json")
    extra = load(Path("/contest"), "receipt.json")
    totals = Counter()
    groups = Counter()
    records = []
    refs = defaultdict(list)
    families = set()
    for batch in range(8):
        root = Path(f"/batch{batch}")
        r, c = load(root, "receipt.json"), load(root, "input.json")
        check(r["index"] == h(base) and r["extra"] == h(extra) and r["input"] == h(c))
        check(r["binding"] == c["binding"] and r["candidate"] == c["manifest"])
        with checked(root, c, "members") as f:
            rows = list(map(json.loads, f))
        check(h([[v["handle"],v["binding"],v["family"],v["role"]] for v in rows]) == c["binding"])
        flags = [Counter() for row in rows]
        facts = [set() for row in rows]
        with checked(root, r, "referrals") as f:
            for raw in f:
                kind, i, *identifier, bits = json.loads(raw)
                check(kind in ("surface", "type") and 0 <= i < len(rows) and 0 < bits < 16)
                flags[i][kind] |= bits
                refs[kind, *identifier].append((rows[i], facts[i], bits))
        actions = dispositions(rows, flags)
        check(Counter(actions) == r["counts"])
        totals.update(actions)
        with checked(root, r, "dispositions") as f:
            for row, fact, flag, action, saved in zip(rows, facts, flags, actions, map(json.loads, f), strict=True):
                check(saved == [row[k] for k in ("handle","binding","family","role")] + [action])
                if action == "hold":
                    records.append((row, flag, fact))
                    families.add(row["family"])
                elif action == "target_overlap":
                    groups["direct_exact_exclusions"] += int(bool(flag["type"] & 4))

    for folder, parent, kind, file in [("prepare",base,"type","types"),
                                        ("prepare",base,"surface","surface"),
                                        ("contest",extra,"surface","prefixes")]:
        with checked(Path("/" + folder), parent, file) as fp:
            for line in fp:
                *identifier, (digest, values) = json.loads(line)
                found = refs.pop((kind, *identifier), None)
                if not found:
                    continue
                right = set(values)
                for row, facts, bits in found:
                    left = set(row[kind][1])
                    common = len(left.intersection(right))
                    small = min(len(left), len(right))
                    union = len(left) + len(right) - common
                    expected = int(common > 0 and 100*common >= (75 if kind=="type" else 70)*union)
                    expected |= 2 * int(common > 0 and 10*common >= 9*small)
                    expected |= 4 * int(digest == row[kind][0])
                    if kind == "type" and identifier[0] in row["names"]:
                        expected |= 8
                        facts.add("name" if identifier[0] == row["names"][0] else "dependency")
                    check(expected == bits)
                    if bits & 3:
                        facts.add("candidate_smaller" if len(left) < len(right) else
                                  "reference_smaller" if len(left) > len(right) else "equal_size")
                        facts.add("min_le_1" if small <= 1 else "min_le_3" if small <= 3 else
                                  "min_le_10" if small <= 10 else "min_gt_10")
                        if common == small:
                            facts.add("contained")
    check(not refs)
    groups["held_family_keys"] = len(families)
    for row, flag, facts in records:
        mask = flag["surface"] | flag["type"]
        causes = []
        for kind in ("surface", "type"):
            for bit, tag in ((1,"jaccard"), (2,"containment"), (4,"exact"), (8,"name_or_dep")):
                if flag[kind] & bit:
                    causes.append(kind + "_" + tag)
        groups["only_" + causes[0] if len(causes)==1 else "multiple" if causes else "inherited"] += 1
        groups.update("any_" + k for k in causes)
        groups.update("any_" + k for k in facts)
        if mask == 2:
            groups["containment_only"] += 1
            groups["only_tiny"] += int(facts.isdisjoint({"min_le_10", "min_gt_10"}))
            groups["only_single"] += int(facts.isdisjoint({"min_le_3","min_le_10","min_gt_10"}))
            groups["only_short_reference"] += int("reference_smaller" in facts and
                                                   facts.isdisjoint({"equal_size","candidate_smaller"}))
    check(totals == {"screen_negative":1049,"target_overlap":2,"hold":9738})
    finish(dict(schema="h9-inspection/1", counts=totals, aggregate=groups,
                manual_pairs=0, model_uses=[], scoring=False, training_authorization=False), [])


if __name__ == "__main__":
    audit()
