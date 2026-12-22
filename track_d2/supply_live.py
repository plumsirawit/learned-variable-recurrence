"""Aggregate-only, pinned supply ledger. No model or protected-side inputs."""

from collections import Counter
import json
from pathlib import Path
from hashlib import sha256
from . import current_actions, shards, scale_store as store
from .corpus import sha
from .shards import require

SNAPSHOT = "d30645f2163191db75fb98915383fb0b7a0fbe8c0e4d2bfde0fa5fa4e56590ff"


def load(p):
    return json.loads(p.read_bytes())


def transitions():
    proof = Path(__file__).resolve().parents[1] / "reports/track_d2/night"
    store.guard()
    link, old = current_actions.traces()
    require(link == load(proof / "actions5.json")["chain"])
    require(
        sha(store.OUT / "syntax_trace_c/receipt.json") == load(proof / "actions6.json")["extra"]
    )
    extra = store.frozen.extra_chains(load(proof / "actions6.json")["extra"])
    require(not extra.keys() & old.keys())
    old.update(extra)
    lengths = []
    with (store.BASE / "direct.jsonl").open("rb") as f:
        for k, u, x, y in map(json.loads, f):
            if k == "whole" and u in old:
                lengths.append(len(current_actions.actions(x, y, old[u])))
    return dict(
        complete_chains=len(lengths),
        observed_steps=sum(lengths),
        multistep_chains=len(lengths) - lengths.count(1),
        multistep_steps=sum(lengths) - lengths.count(1),
        admitted_transitions=0,
    )


def coverage(root, doc):
    totals = store.verify_read(root, SNAPSHOT, doc)
    for role in store.ROLES:
        for rank in range(3):
            # Constant-memory cursor round trip at a non-shard-aligned cut.
            def scan(cursor=None):
                return shards.read(root, SNAPSHOT, role, rank, 3, cursor)

            it = scan()
            for _ in range(37):
                c, _, _ = next(it)
            for a, b in zip(it, scan(json.loads(json.dumps(c))), strict=True):
                require(a == b)
    answers = Counter(
        sha256(raw[2 * start : -2]).hexdigest()
        for _, raw, start in shards.read(root, SNAPSHOT, "whole")
    )
    totals["whole"]["distinct_answers"] = len(answers)
    totals["whole"]["max_answer_multiplicity"] = max(answers.values())
    return totals


def reconcile_visible(inventory, packed, proof):
    """Separate duplicates dropped during append from earlier within-offer holds."""
    count = packed["records"]
    answer = packed["labels"] - count if proof else 0
    require(0 <= answer <= packed["content"])
    kept = Counter(records=count, input=packed["content"] - answer, answer=answer)
    received = inventory["admitted"]
    require(kept <= received)
    removed = received - kept
    require(removed["records"] == packed["duplicates"])
    if removed["records"]:
        inventory["cross_offer_duplicate"] = removed
    else:
        require(not removed)
    inventory["admitted"] = kept


def pending_math(reg, review, tokenizer):
    """Require the screened, replayed and post-replay inventories to reconcile."""
    draft, post = review["draft"], review["post_replay"]
    require(review["vocab_measurement"] == tokenizer and not review["training_authorization"])
    require(all(x["uses"] == [] and x["admitted"] == 0 for x in (review, draft, post)))
    require(
        draft["register"] == review["sha256"] and not draft["release"] and not review["release"]
    )
    require(sha256(shards.encode(draft)).hexdigest() == post["parent"])
    require(set(draft["selection"]) == set(reg))
    require(
        set(draft["inventory"])
        == set(post["inventory"])
        == {k for k, r in reg.items() if r["retained"]}
    )
    pending = Counter()
    for label, entry in reg.items():
        n = entry["retained"]
        require(
            n == draft["selection"][label]["selected"]
            and n <= entry["outcomes"].get("screen_negative", 0)
        )
        require(sum(entry["outcomes"].values()) == entry["offer"]["roles"]["proof_supervision"])
        if not n:
            continue
        verified = draft["inventory"][label]["verified"]
        require(post["inventory"][label] == {"clean": verified} and n == verified["records"])
        require(all(type(verified[k]) is int and verified[k] > 0 for k in ("input", "answer")))
        pending.update(verified)
    return pending


def distribution_counts(review, reg):
    require(not review["uses"] and not review["training_authorization"] and not review["release"])
    require(review["admitted"] == 0 and review["draft"].keys() == reg.keys())
    counts, outcomes = Counter(), Counter()
    for name, entry in reg.items():
        draft = review["draft"][name]
        require(draft["register"] == review["sha256"] and draft["evidence"] == review["evidence"])
        require(not entry["uses"] and not draft["uses"] and draft["admitted"] == 0)
        require(sum(entry["outcomes"].values()) == entry["offer"]["roles"]["proof_supervision"])
        require(set(draft["inventory"]) == {"replayed"})
        inv = draft["inventory"]["replayed"]
        require(inv["records"] == entry["retained"] <= entry["outcomes"]["screen_negative"])
        require(all(type(inv[k]) is int and inv[k] > 0 for k in ("input", "answer")))
        counts.update(inv)
        outcomes.update(entry["outcomes"])
    return counts, outcomes


def census():
    m, e = store.verified()
    folder = store.ROOT / store.STAGED
    other = store.ROOT / store.FRESH
    require(sha(folder / SNAPSHOT) == sha(other / SNAPSHOT) == SNAPSHOT)
    doc = load(folder / SNAPSHOT)
    require(
        doc["parents"]
        == [store.screened_verify.CURRENT, *(r["pin"] for r in store.OFFERS.values())]
    )
    require(
        doc["config"]["loader"] == sha(Path(shards.__file__))
        and doc["config"]["builder"] == sha(Path(store.__file__))
        and doc["config"]["verifier"] == sha(Path(store.screened_verify.__file__))
        and doc["config"]["frozen"] == sha(Path(store.frozen.__file__))
        and doc["config"]["registry"]
        == sha(Path(store.__file__).with_name("positive_proofs.json"))
    )
    for _, _, key, _ in doc["chunks"]:
        require(sha(other / key) == key)
    streams = coverage(folder, doc)
    reports = store.ROOT.parent / "lvr-track-e/reports/track_e"
    register = reports / "screening2.json"
    ledger = load(reports / "lineage.json")
    require(sha(register) == ledger["screened_offers"]["sha256"])
    for name, r in e.items():
        require(ledger[store.OFFERS[name]["key"]]["decision"] == r)
    reg = load(register)
    latest = reports / "screening3.json"
    require(sha(latest) == ledger["screening3"]["sha256"])
    more = load(latest)
    require(reg.keys().isdisjoint(more))
    reg.update(more)
    diagnostic = ledger["incidence_diagnostic"]
    require(
        diagnostic["register"] == sha(latest)
        and diagnostic["uses"] == []
        and diagnostic["admitted"] == 0
        and diagnostic["graphs"] == reg["incidence"]["retained"]
    )
    distribution = reports / "screening4.json"
    require(sha(distribution) == ledger["screening4"]["sha256"])
    new = load(distribution)
    require(reg.keys().isdisjoint(new))
    reg.update(new)
    domains = reports / "screening5.json"
    domain_review = ledger["screening5"]
    require(sha(domains) == domain_review["sha256"])
    domain_reg = load(domains)
    require(reg.keys().isdisjoint(domain_reg))
    reg.update(domain_reg)
    waves = reports / "screening6.json"
    wave_review = ledger["screening6"]
    require(sha(waves) == wave_review["sha256"])
    wave_reg = load(waves)
    require(reg.keys().isdisjoint(wave_reg))
    reg.update(wave_reg)
    long_path = reports / "screening7.json"
    long_review = ledger["screening7"]
    require(sha(long_path) == long_review["sha256"])
    long_reg = load(long_path)
    require(reg.keys().isdisjoint(long_reg))
    reg.update(long_reg)
    mid_path = reports / "screening8.json"
    mid_review = ledger["screening8"]
    require(sha(mid_path) == mid_review["sha256"])
    mid_reg = load(mid_path)
    require(reg.keys().isdisjoint(mid_reg))
    reg.update(mid_reg)
    parallel_path = reports / "screening12.json"
    parallel_review = ledger["screening12"]
    parallel_reg = load(parallel_path)
    horiz_path = reports / "screening11.json"
    horiz_review = ledger["screening11"]
    horiz_reg = load(horiz_path)
    front_path = reports / "screening9.json"
    extra_path = reports / "screening10.json"
    front_review, extra_review = ledger["screening9"], ledger["screening10"]
    front_reg, extra_reg = load(front_path), load(extra_path)
    for path, batch, decisions in (
        (front_path, front_reg, front_review),
        (extra_path, extra_reg, extra_review),
        (parallel_path, parallel_reg, parallel_review),
        (horiz_path, horiz_reg, horiz_review),
    ):
        require(sha(path) == decisions["sha256"] and reg.keys().isdisjoint(batch))
        reg.update(batch)
    release_registers = ledger["release_verification_62"]["registers"]
    external = {}
    for i in ("13", "14"):
        path = reports / ("screening" + i + ".json")
        require(sha(path) == release_registers[i])
        batch = load(path)
        require(reg.keys().isdisjoint(batch))
        for label, entry in batch.items():
            a, b = e[label], e["source_" + label]
            require(a["replay"] == b["replay"] == [x[-1] for x in ledger["release_verification_62"]["replays"]])
            require(a["license"] == b["license"] == "MIT")
            require(a["admitted"] == b["admitted"] == a["verified"] == b["verified"])
        reg.update(batch)
        external.update(batch)
    volume = ledger["release_verification_64"]
    for i, expected in volume["registers"].items():
        path = reports / ("screening" + i + ".json")
        require(sha(path) == expected)
        for label, entry in load(path).items():
            if label not in volume["cohorts"]:
                continue
            require(label not in reg)
            a, b = e[label], e["source_" + label]
            require(a["replay"] == b["replay"] == [x[-1] for x in volume["replays"]])
            require(a["license"] == b["license"] == "MIT")
            require(a["admitted"] == b["admitted"] == a["verified"] == b["verified"])
            reg[label] = external[label] = entry
    require(set(volume["cohorts"]) <= set(external))
    nested = ledger["release_verification_65"]
    path = reports / "screening18.json"
    require(sha(path) == nested["register"])
    entries = load(path)
    for label in nested["cohorts"]:
        a, b = e[label], e["source_" + label]
        require(a["replay"] == b["replay"] == [x[-1] for x in nested["replays"]])
        require(a["license"] == b["license"] == "MIT")
        require(a["admitted"] == b["admitted"] == a["verified"] == b["verified"])
        if label == "bhptrecovery":
            for prefix in ("", "source_"):
                old = e[prefix + "bhptscalebhpt"]
                retry = e[prefix + label]
                require(all(old[k] == retry[k] for k in ("offer", "subset", "rights", "parser", "rows")))
                counts = sum(map(Counter, retry["inventory"].values()), Counter())
                require(counts == Counter(old["inventory"]["dependency_hold"]))
            continue
        require(label not in reg)
        reg[label] = external[label] = entries[label]
    follow = ledger["release_verification_68"]
    path = reports / "screening19.json"
    require(sha(path) == follow["register"])
    entries = load(path)
    require(set(entries) == {*follow["cohorts"], "nested2mathecon"})
    for label in follow["cohorts"]:
        require(label not in reg and label != "nested2mathecon")
        a, b = e[label], e["source_" + label]
        require(a["replay"] == b["replay"] == [x[-1] for x in follow["replays"]])
        require(a["license"] == b["license"] == "MIT")
        require(a["admitted"] == b["admitted"] == a["verified"] == b["verified"])
        reg[label] = external[label] = entries[label]
    economics = ledger["release_verification_70"]
    require(set(economics["cohorts"]) == {
        "mathecon", "mateconvolume", "nestedmathecon", "nested2mathecon"
    })
    for label in economics["cohorts"]:
        scope = economics["scopes"][label]
        path = reports / f"screening{scope[1]}.json"
        require(sha(path) == scope[3] == economics["registers"][label])
        require(label not in reg and label == scope[0])
        a, b = e[label], e["source_" + label]
        require(a["replay"] == b["replay"] == [x[-1] for x in economics["replays"]])
        require(a["license"] == b["license"] == "Apache-2.0")
        require(a["packet"] == b["packet"] == scope[5])
        require(a["producer"] == b["producer"] == scope[6])
        require(a["admitted"] == b["admitted"] == a["verified"] == b["verified"])
        reg[label] = external[label] = load(path)[label]
    projects = ledger["release_verification_72"]
    require(sha(reports / "paired436.json") == projects["paired"])
    require(set(projects["cohorts"]) == set(projects["scopes"]) == set(projects["by_cohort"]))
    for label in projects["cohorts"]:
        scope = projects["scopes"][label]
        path = reports / f"screening{scope[1]}.json"
        require(sha(path) == scope[3] == projects["registers"][label])
        require(label not in reg and label == scope[0])
        project = projects["projects"][projects["by_cohort"][label]]
        require(project["review"]["held"] == 0 and project["paired"] == projects["paired"])
        require(project["software"] == projects["exporter"])
        a, b = e[label], e["source_" + label]
        require(a["replay"] == b["replay"] == [x[-1] for x in project["evidence"]])
        require(a["replay"][-1] == project["review"]["review"])
        require(a["license"] == b["license"] == "Apache-2.0")
        require(a["packet"] == b["packet"] == scope[5])
        require(a["producer"] == b["producer"] == scope[6])
        require(a["admitted"] == b["admitted"] == a["verified"] == b["verified"])
        for key in (label, "source_" + label):
            require(store.OFFERS[key]["pin"] == project["roles"][key])
        reg[label] = external[label] = load(path)[label]
    require(sum(e[k]["admitted"] for k in projects["cohorts"]) == projects["confirmed"])
    native = reports / "native73.json"
    registry = sha(native)
    require(registry == "2dca8473645be25d35c01892672887e0a59b450a8c6a96bb1593945c57f5f760")
    native_grants = load(native)["grants"]
    native_registers = dict(projects["registers"])
    newer = reports / "extended76.json"
    extension = sha(newer)
    require(extension == "ccba1b903957a14f55a8c0b0663b364743d1efca81b905e8f6b895896a7e9281")
    expanded = load(newer)["grants"]
    require(not expanded.keys() & native_grants.keys())
    native_grants.update(expanded)
    for revision, screen, evidence in (
        ("74", 24, registry), ("75", 23, registry),
        ("76i", 25, extension), ("76g", 26, extension),
    ):
        update = ledger[f"release_verification_{revision}"]
        require(update["registry"] == evidence and not update["training"] and not update["release"])
        audit = update["review"]
        for item in audit.values():
            require(sha256(shards.encode(item["report"])).hexdigest() == item["pin"])
        claims = audit["claims"]["report"]
        require(claims["owner"] == audit["owners"]["pin"] and claims["dependencies"]["held"] == 0)
        require(claims["lanes"] == update["paired"])
        require(sha256(shards.encode(update["first"])).hexdigest() == update["paired"][0])
        require(audit["owners"]["report"]["matched"] == update["first"]["passed"])
        require(set(update["cohorts"]) == claims["decisions"].keys())
        replay = [*update["paired"], claims["owner"], claims["dependencies"]["review"], audit["claims"]["pin"]]
        path = reports / f"screening{screen}.json"
        for label in update["cohorts"]:
            require(label not in reg)
            grant = native_grants[label]
            require(sha(path) == grant["register"])
            native_registers[label] = grant["register"]
            for name, role in [(label, "proof_supervision"), ("source_" + label, "source_lm")]:
                original = e[name]
                require(original["license"] == "Apache-2.0" and original["replay"] == replay)
                require(original["offer"] == grant["manifests"][role] and original["packet"] == grant["transport"])
                require(original["producer"] == grant["producer"] and original["retained"] == grant["selected"])
                require(original["admitted"] == original["verified"] == claims["decisions"][label]["ready"])
                if revision != "74":
                    require(update["roles"][role.split("_")[0] + "_" + label] == store.OFFERS[name]["pin"])
            reg[label] = external[label] = load(path)[label]
    for revision, project, files, submitted in (
        (79, "ExactOverlaps", 111, 195),
        (80, "MathResearch", 269, 448),
    ):
        axel = ledger[f"release_verification_{revision}"]
        native79 = reports / "native79.json"
        require(sha(native79) == axel["registry"] == "ddd62a3b473e36a9afda0789e1fed147a6374e7fcb507e905075d59ddd70cc78")
        grants79 = load(native79)["grants"]
        checked = axel["review"]
        require(not axel["training"] and not axel["release"] and axel["teacher"] is None)
        require(sha256(shards.encode(checked)).hexdigest() == axel["claims"])
        require(set(checked["lanes"]) == {"a", "b", "owner"})
        require(set(axel["cohorts"]) == checked["decisions"].keys())
        for lane, receipt in checked["lanes"].items():
            report = axel["reports"][lane]
            require(sha256(shards.encode(report)).hexdigest() == receipt)
            require(report["finished"] and report["build"] == checked["build"] and report["lane"] == lane)
            require(report["project"] == project and report["files"] == files)
            require(report["passed"] == report["submitted"] == submitted)
        if revision == 80:
            build = axel["build_report"]
            require(sha256(shards.encode(build)).hexdigest() == checked["build"])
            require(build["finished"] and build["matched"] == 2171 and not build["pilot"])
            require(checked["dependencies"]["modules"] == 534)
        serial = [checked["lanes"][lane] for lane in ("a", "b", "owner")]
        serial.extend([checked["dependencies"]["review"], axel["claims"]])
        for label in axel["cohorts"]:
            grant = grants79[label]
            path = reports / ("screening27.json" if label == "axeloverlapsexpansion" else "screening28.json")
            require(label not in reg and sha(path) == grant["register"])
            require(sha256(shards.encode(grant)).hexdigest() == checked["grants"][label])
            native_registers[label] = grant["register"]
            for name, role in [(label, "proof_supervision"), ("source_" + label, "source_lm")]:
                original = e[name]
                require(original["license"] == "MIT" and original["replay"] == serial)
                require(original["offer"] == grant["manifests"][role] and original["packet"] == grant["transport"])
                require(original["producer"] == grant["producer"] and original["retained"] == grant["selected"])
                require(original["admitted"] == original["verified"] == checked["decisions"][label]["ready"])
                require(axel["roles"][role.split("_")[0] + "_" + label] == store.OFFERS[name]["pin"])
            reg[label] = external[label] = load(path)[label]
    extra81 = ledger["release_verification_81"]
    intake = reports / "intake81.json"
    require(sha(intake) == extra81["registry"] == "6343e28ac7cc4b99391427e6eb829bac93fe758d578f588c62735d8313aae5c1")
    require(not extra81["training"] and not extra81["release"] and extra81["teacher"] is None)
    grants81 = dict(load(intake)["grants"], foundationpilot=grants79["foundationpilot"])
    for project, license_id, submitted, cohorts in (
        ("MathResearch", "MIT", 301, {"axelresearchwide": 29}),
        ("Foundation", "Apache-2.0", 251, {"foundationpilot": 28, "foundationexpansion": 30}),
    ):
        item = extra81["projects"][project]
        reviewed = item["review"]
        require(sha256(shards.encode(reviewed)).hexdigest() == item["claims"])
        require(reviewed["project"] == project and reviewed["license"] == license_id)
        require(set(reviewed["lanes"]) == {"a", "b", "owner"})
        require(set(reviewed["decisions"]) == set(cohorts))
        for lane, digest in reviewed["lanes"].items():
            report = reviewed["reports"][lane]
            require(report["project"] == project and report["lane"] == lane)
            require(report["finished"] and report["passed"] == report["submitted"] == submitted)
            require(sha256(shards.encode(report)).hexdigest() == digest)
        for label, decision in reviewed["decisions"].items():
            grant = grants81[label]
            path = reports / f"screening{cohorts[label]}.json"
            require(label not in reg and sha(path) == grant["register"])
            require(sha256(shards.encode(grant)).hexdigest() == reviewed["grants"][label])
            native_registers[label] = grant["register"]
            replay = reviewed["evidence"][label] + [reviewed["dependencies"]["review"], item["claims"]]
            for name, role in [(label, "proof_supervision"), ("source_" + label, "source_lm")]:
                original = e[name]
                require(original["license"] == license_id and original["replay"] == replay)
                require(original["offer"] == grant["manifests"][role] and original["packet"] == grant["transport"])
                require(original["producer"] == grant["producer"] and original["retained"] == grant["selected"])
                require(original["admitted"] == original["verified"] == decision["ready"])
                require(extra81["roles"][role.split("_")[0] + "_" + label] == store.OFFERS[name]["pin"])
            reg[label] = external[label] = load(path)[label]
    supplement = ledger["release_verification_83"]
    claim = supplement["review"]
    require(sha256(shards.encode(claim)).hexdigest() == supplement["claims"]
            == "52d4f3235edea03189ea7f74c831b269c4ec42d36c82b27bf03123d8cfd76787")
    require(claim["parent"] == extra81["projects"]["Foundation"]["claims"])
    require(claim["ready"] == claim["retained"] == 168 and not claim["holds"])
    require(not supplement["training"] and not supplement["release"] and supplement["teacher"] is None)
    for prefix in ("", "source_"):
        old = e[prefix + "foundationexpansion"]
        alias = prefix + "foundationclosure"
        retry = e[alias]
        key = store.OFFERS[alias]["key"]
        require(supplement["roles"][key] == store.OFFERS[alias]["pin"])
        require(all(old[k] == retry[k] for k in (
            "batch", "offer", "subset", "rights", "parser", "rows", "packet", "license", "producer"
        )))
        require(retry["replay"] == old["replay"] + [claim["lanes"][i] for i in ("a", "b")] + [supplement["claims"]])
        require(retry["admitted"] == retry["retained"] == retry["verified"] == claim["ready"])
        require(retry["inventory"] == {"admitted": old["inventory"]["source_review"]})
        for lane in (0, 1):
            def audit(label):
                f = store.paths(prefix + label)[lane] / "audit.json"
                require(sha(f) == e[prefix + label]["audit"])
                return load(f)

            previous = audit("foundationexpansion")
            require(audit("foundationclosure") == {k: "admitted" for k, v in previous.items() if v == "source_review"})
    intake84 = reports / "intake84.json"
    wave84 = ledger["release_verification_84"]
    require(sha(intake84) == wave84["registry"] == "4f44ab533b50b2ae27a480151aadf1f7018dc3256c0f9df9b5b180aad2fa405a")
    batch84 = load(intake84)
    grant = batch84["research"]
    label = "axelresearchbreadth"
    path = reports / "screening31.json"
    require(label not in reg and sha(path) == grant["register"])
    require(not wave84["release"] and not wave84["training"] and wave84["teacher"] is None)
    proof = wave84["review"]
    require(sha256(shards.encode(proof)).hexdigest() == wave84["claims"])
    require(proof["project"] == "MathResearch" and proof["license"] == "MIT")
    require(sha256(shards.encode(grant)).hexdigest() == proof["grants"][label])
    require(set(proof["lanes"]) == {"a", "b", "owner"})
    for lane, receipt in proof["lanes"].items():
        report = proof["reports"][lane]
        require(sha256(shards.encode(report)).hexdigest() == receipt and report["lane"] == lane)
        require(report["finished"] and report["build"] == batch84["proof_build"])
        require(report["files"] == 228 and report["passed"] == report["submitted"] == 328)
        require(report["grants"] == proof["grants"] and report["selected"] == grant["selected"])
    series = [proof["lanes"][lane] for lane in ("a", "b", "owner")]
    require(series == proof["evidence"][label])
    for name, role in [(label, "proof_supervision"), ("source_" + label, "source_lm")]:
        original = e[name]
        require(original["license"] == "MIT")
        require(original["replay"] == series + [proof["dependencies"]["review"], wave84["claims"]])
        require(original["offer"] == grant["manifests"][role] and original["packet"] == grant["transport"])
        require(original["producer"] == grant["producer"] and original["retained"] == grant["selected"])
        require(original["admitted"] == original["verified"] == proof["decisions"][label]["ready"])
        require(wave84["roles"][store.OFFERS[name]["key"]] == store.OFFERS[name]["pin"])
    native_registers[label] = grant["register"]
    reg[label] = external[label] = load(path)[label]
    source84 = ledger["source_verification_84"]
    require(source84["intake"] == sha(intake84) and source84["grant"] == batch84["definitions"])
    require(source84["pins"] == batch84["source_pins"] and source84["closures"] == batch84["definition_closures"])
    for lane, receipt in source84["pins"].items():
        require(sha256(shards.encode(batch84["source_checks"][lane])).hexdigest() == receipt)
    wave86 = ledger["release_verification_86"]
    require(sha256(shards.encode(wave86)).hexdigest() == store.ALPHA_REVIEW)
    reviewed = reports / "alpha85.json"
    require(sha(reviewed) == wave86["registry"])
    checks = wave86["verification"]
    require(sha256(shards.encode(checks)).hexdigest() == wave86["dependency_review"])
    require(checks["roots"] == 18 and checks["minimum"] > 0)
    for lane, receipt in checks["lanes"].items():
        require(sha256(shards.encode(checks["checks"][lane])).hexdigest() == receipt)
    label = "alphacentauripilot"
    path = reports / "screening32.json"
    grant = wave86["proof"]
    require(label not in reg and sha(path) == grant["register"])
    proof = load(reviewed)["readback"]
    require(proof["grant"] == grant and proof["formal_pass"] == proof["verified"] == 16)
    series = [proof["lanes"][k] for k in ("a", "b", "owner")]
    for name, role in [(label, "proof_supervision"), ("source_" + label, "source_lm")]:
        original = e[name]
        require(original["license"] == "Apache-2.0")
        require(original["replay"] == series + [wave86["dependency_review"]])
        require(original["packet"] == grant["transport"] and original["offer"] == grant["manifests"][role])
        require(original["producer"] == grant["producer"] and original["retained"] == grant["selected"])
        require(original["admitted"] == original["verified"] == proof["formal_pass"])
        require(wave86["roles"][store.OFFERS[name]["key"]] == store.OFFERS[name]["pin"])
    native_registers[label] = grant["register"]
    reg[label] = external[label] = load(path)[label]
    outcomes = Counter()
    retained = 0
    for offer in reg.values():
        outcomes.update(offer["outcomes"])
        retained += offer["retained"]
    for name, r in e.items():
        if name in store.DEFINITIONS:
            continue
        name = name.removeprefix("source_")
        if name in ("bhptrecovery", "foundationclosure"):
            continue
        require(reg[name]["subset"] == r["subset"] and reg[name]["retained"] == r["retained"])
    review = ledger["screened_offers"]["fourth_crosswalk"]
    require(
        review["replay"]["register"] == sha(register)
        and review["vocab_measurement"] == m["tokenizer"]
    )
    drafts = Counter()
    for entries, cohort_review in (
        (domain_reg, domain_review),
        (wave_reg, wave_review),
        (mid_reg, mid_review),
        (front_reg, front_review),
        (parallel_reg, parallel_review),
        (horiz_reg, horiz_review),
    ):
        projected = pending_math(entries, cohort_review, m["tokenizer"])
        pending = Counter()
        for label, entry in entries.items():
            if not entry["retained"]:
                require(label not in e and "source_" + label not in e)
                continue
            expected = cohort_review["draft"]["inventory"][label]["verified"]
            if label in e:
                require(
                    "source_" + label in e and e[label]["inventory"] == {"admitted": expected}
                )
                require(
                    e[label]["replay"]
                    == e["source_" + label]["replay"]
                    == cohort_review["draft"]["replay"]
                )
                projected.subtract(expected)
            else:
                require("source_" + label not in e)
                pending.update(expected)
        require(projected == pending)
        drafts.update(pending)
    # Draft receipts stay non-admitting. Confirm each later grant separately.

    for distribution_review, batch in ((long_review, long_reg), (extra_review, extra_reg)):
        distribution_counts(distribution_review, batch)
        for name in batch:
            expected = distribution_review["draft"][name]
            if name not in e:
                require("source_" + name not in e)
                drafts.update(expected["inventory"]["replayed"])
                continue
            require(e[name]["inventory"] == {"admitted": expected["inventory"]["replayed"]})
            require(e[name]["replay"] == e["source_" + name]["replay"] == expected["replay"])
    for name, counts in review["draft_inventory"].items():
        require(
            name != "init"
            and counts["records"] == reg[name]["retained"] == review["counts"][name]["verified"]
        )
        if name not in e:
            drafts.update(counts)
    require(
        drafts["records"]
        == retained
        - diagnostic["graphs"]
        - sum(r["retained"] for k, r in e.items() if not k.startswith("source_") and k not in ("bhptrecovery", "foundationclosure"))
    )
    inv = {}
    sources = {}
    extra = Counter()
    added = Counter()
    definitions = Counter()
    for i, (name, v) in enumerate(e.items(), 1):
        if name in store.DEFINITIONS:
            block = doc["totals"][i]
            require(set(block) == {"source"})
            totals = block["source"]
            require(totals["records"] == v["admitted"] and not totals.get("duplicates", 0))
            require(totals["content"] == v["content"] and not totals.get("labels", 0))
            definitions.update(totals)
            continue
        inventory = dict(v["inventory"])
        # The supplement reclassifies only the original dependency holds.
        if name.removeprefix("source_") == "bhptscalebhpt":
            inventory.pop("dependency_hold")
        if name.removeprefix("source_") == "foundationexpansion":
            inventory.pop("source_review")
        if name.startswith("source_"):
            for role, r in inventory.items():
                sources.setdefault(role, Counter()).update(r)
            extra.update(doc["totals"][i]["source"])
            continue
        for role, r in inventory.items():
            inv.setdefault(role, Counter()).update(r)
        added.update(doc["totals"][i]["whole"])
    reconcile_visible(inv, added, True)
    reconcile_visible(sources, extra, False)
    require(added["duplicates"] == extra["duplicates"] and added["content"] == extra["content"])
    require(
        inv["admitted"]["records"] == added["records"]
        and inv["admitted"]["answer"] + added["records"] == added["labels"]
    )
    content = sum(r["input"] + r["answer"] for r in inv.values())
    dense = doc["totals"][0]["source"]["content"]
    require(
        dense == m["dense_content"]
        and extra["records"] == added["records"] == sources["admitted"]["records"]
    )
    require(extra["content"] == sources["admitted"]["input"])
    dense += extra["content"] + definitions["content"]
    # Type identities were globally deduplicated in custody before the text filter.
    # Definitions have a separate type/value identity. Never inflate theorem coverage.
    families = (streams["source"]["records"] + streams["whole"]["records"]
                - extra["records"] - definitions["records"])
    return dict(
        snapshot=SNAPSHOT,
        parents=doc["parents"],
        e_consumer=store.E_REV,
        producer={k: v["producer"] for k, v in e.items()},
        tokenizer=m["tokenizer"],
        register=sha(register),
        shards=len(doc["chunks"]),
        streams=streams,
        dense_content=dense,
        structural_families=families,
        transitions=transitions(),
        screened=dict(
            cohorts=len(reg),
            additional_register=sha(latest),
            distribution_register=sha(distribution),
            domain_register=sha(domains),
            wave_register=sha(waves),
            long_register=sha(long_path),
            mid_register=sha(mid_path),
            front_register=sha(front_path),
            extra_register=sha(extra_path),
            parallel_register=sha(parallel_path),
            horizontal_register=sha(horiz_path),
            external_registers={k: release_registers[k] for k in ("13", "14")},
            nested_register=nested["register"],
            nested_cohorts=nested["cohorts"],
            screening19_register=follow["register"],
            screening19_cohorts=follow["cohorts"],
            economics_registers=economics["registers"],
            native_registers=native_registers,
            release_volume=volume["registers"],
            release_volume_cohorts=volume["cohorts"],
            diagnostic_only=diagnostic["graphs"],
            outcomes=outcomes,
            retained=retained,
            pending_projection=drafts["records"],
            draft_only=drafts,
            review_revision="b15795d8bd8e13e0ff4f4cccefb7f6962093323039c0e0d0b21d8b20bd9ca0d5",
        ),
        source_only_definitions=dict(records=definitions["records"], content=definitions["content"],
                                     proof_labels=0, register=store.DEFINITION_REVIEW,
                                     foundation_register=store.FOUNDATION_REVIEW,
                                     alpha_register=store.ALPHA_REVIEW),
        proof_supply=dict(
            inventory=inv,
            verified_original=sum(
                v["verified"] for k, v in e.items() if not k.startswith("source_")
            ),
            offered_content=content,
            added_content=added["content"],
            excluded_content=content - added["content"],
            added_dense=extra["content"],
            dense_inventory=sources,
            shared_declarations=extra["records"],
            unmeasured_held_released=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"] for r in external.values()
            ),
            unmeasured_held_domains=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in domain_reg.values()
            ),
            unmeasured_held_waves=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in wave_reg.values()
            ),
            unmeasured_held_mid=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"] for r in mid_reg.values()
            ),
            unmeasured_held_parallel=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in parallel_reg.values()
            ),
            unmeasured_held_horizontal=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in horiz_reg.values()
            ),
            unmeasured_held_front=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in front_reg.values()
            ),
            unmeasured_held_extra=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in extra_reg.values()
            ),
            unmeasured_held_long=sum(
                r["offer"]["roles"]["proof_supervision"] - r["retained"]
                for r in long_reg.values()
            ),
            unmeasured_held_fields=reg["fields"]["offer"]["roles"]["proof_supervision"]
            - reg["fields"]["retained"],
        ),
        forecast_days={
            str(goal): {
                str(rate): round((goal - dense) / rate, 3) for rate in (100000, 1000000, 10000000)
            }
            for goal in (10000000, 50000000, 250000000, 2000000000)
        },
        observed_new_dense_per_day=None,
        zahedi_teacher_jobs=3,
        synthetic_teacher_jobs=1,
        zahedi_teacher_admitted=0,
        producer_pilot=dict(
            revision="0a06bca",
            proof_attempts=16,
            first_pass=11,
            proof_invocation_seconds=78.29,
            proof_decode_tokens_per_second=round(2269 / 26.45, 2),
            proof_attempts_per_invocation_hour=round(16 * 3600 / 78.29, 2),
            procedural_pairs_per_second=round(595 / 143.04, 2),
            procedural_strategies=2,
            admitted=0,
        ),
        replay_rows_per_second=dict(init=round(3420 / 13.52, 2), draft=round(1594 / 23.99, 2)),
        real_build_content_per_second=round(
            sum(t["content"] for p in doc["totals"] for t in p.values()) / 18.37930439802585
        ),
        training=False,
        scoring=False,
        release=False,
    )


if __name__ == "__main__":
    print(json.dumps(census(), indent=2, sort_keys=True))
