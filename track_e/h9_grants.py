"""Verify additive role metadata against original complete offers. No replay grant."""

import json
from pathlib import Path
from . import cache_grants as cg, link88, paired90, screen_subset, transport
from .digest_offer import check, pin, encode
from .evidence_join import digest

REPORT = Path(__file__).resolve().parents[1] / "reports/track_e"
PRODUCER = "0ba078552e916c748c24edd65b9de28110c38f2a"
REGISTER = "51eaa9311b514b123208ab8c326b5ac5d86c87bd0a5ceec0eb0cfc4d797e3ef2"
PACKETS = {
    "differentialfinalbreadth0": "152dc760ae4cd885762d3a8ccbda163b3d3f4edbf36b73927b2eb375aac0a9db",
    "differentialfinalbreadth1": "b311dcc3eba4e64e8d4a0ef8d38b0f24243cd8b4782cce524418fe8c80eef3a2",
    "differentialfinalbreadth2": "5cd7830de2329faafcd32c56009b307d9ac06d504ce4b848eac489e0e6c85d2c",
    "geometrymemoryrecovery": "0517551c5ece8cbe9ab3b429de719fcbb7767e8feb3571ac3d639138608ef456",
    "differentialadditional": "509c417aab37ca579f15f4530bdf006238d1998f1c0ff9aee75f0c8f06eb9a78",
    "classfieldrecovery": "32aa61e5b8bc9fa5d2bacdf2ae0a8d6fd0d7e67120b22e6db43a7e24edb6ec96",
    "classfieldmemoryrecovery": "fd9130177b1404e9728a30dee1643d919e98f35d73b7603da4c744992678dcd7",
    "infogeometrypilot": "0bc4475aaadc5bdcc91b521b9b8771b0090fd5f919a2d4dee90f33fb2033031b",
}


def verify(private, guard):
    guard()
    raw = (REPORT / "screening_reuse1.json").read_bytes()
    check(pin(raw) == REGISTER)
    reg = json.loads(raw)
    check(reg["additional_only"] and not reg["admitted"] and not reg["uses"])
    final = (REPORT / "paired93.json").read_bytes()
    check(
        pin(final) == "723daf49029c8bb4b13ab42b1aec9a45f5fa882dfa746707f204ac939f708fc3"
    )
    scopes = [*link88.SCOPES, *paired90.SCOPES, json.loads(final)["scope"]]
    check(
        len(scopes) == 8
        and {s[0] for s in scopes} == PACKETS.keys() == reg["offers"].keys()
    )
    result = {}
    total = 0
    for scope in scopes:
        label, n, slot, _, packet, old, _ = scope
        original = cg.verify(private, guard, scope)
        item = reg["offers"][label]
        entry = json.loads((REPORT / f"screening{n}.json").read_bytes())[label]
        check(
            item["manifest"] == entry["manifest"]
            and item["parent"] == entry["comparison"]
        )
        source, _ = cg.w.packet(private, packet, guard)
        directory = source / entry["offer"]["batch_id"]
        prior = screen_subset.load(
            directory, private / "screening2" / f"additional{slot}.json", entry
        )
        path = private / "screening-reuse1" / (label + ".json")
        raw = transport.read(path.parent, path.name)
        check(pin(raw) == item["subset"])
        entry.update(
            subset=item["subset"],
            comparison=reg["comparison"],
            retained=len(json.loads(raw)["rows"]),
        )
        extra = screen_subset.load(directory, path, entry)
        check(prior.keys().isdisjoint(extra))
        total += len(extra)
        before, prior_pins = cg.w.packet(private, old, guard)
        after, pins = cg.w.packet(private, PACKETS[label], guard)
        check(len(pins) == 8)
        roles = {}
        for kind, role in [("source", "source_lm"), ("original", "proof_supervision")]:
            a = f"e-{kind}-{label}-20261222-01"
            b = a[:-2] + "02"
            old_manifest = json.loads(transport.read(before / a, "manifest.json"))
            check(prior_pins[a + "/manifest.json"] == original["manifests"][role])
            expected = dict(
                old_manifest,
                batch_id=b,
                producer_commit=PRODUCER,
                exclusion_digest=item["subset"],
            )
            m = pins[b + "/manifest.json"]
            check(pin(encode(expected) + b"\n") == m)
            check(pins[b + ".rows.json"] == prior_pins[a + ".rows.json"])
            parser = json.loads(transport.read(before, a + ".parser.json"))
            check(
                json.loads(transport.read(after, b + ".parser.json"))
                == dict(parser, manifest=m)
            )
            graph = json.loads(transport.read(before, a + ".rights.json"))
            root = graph["nodes"].pop(graph["root"])
            root["sha256"] = graph["artifact_sha256"] = m
            ev = root["evidence"]
            check(ev["batch_id"] == a and ev["producer_commit"] == old_manifest["producer_commit"])
            check(ev["consumer_acceptance_required"] is True)
            ev.update(batch_id=b, producer_commit=PRODUCER, required_consumer_subset=item["subset"])
            graph["root"] = digest(root)
            graph["nodes"][graph["root"]] = root
            check(graph == json.loads(transport.read(after, b + ".rights.json")))
            roles[role] = m
        result[label] = roles
        guard()
    check(total == 6867)
    return dict(
        register=REGISTER,
        producer=PRODUCER,
        manifests=result,
        positive=total,
        admitted=0,
        uses=[],
        publication=False,
        training=False,
    )
