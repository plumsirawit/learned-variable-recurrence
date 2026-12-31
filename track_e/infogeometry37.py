"""Screening37 evidence integrity. No dependency or training grants."""
from . import breadth, paired90
from .digest_offer import check, pin, encode

DELIVERY = dict(
    packet="41459896462833cbbafc0f72ca085312c11bf870b86cadf4715403ac42b54c19",
    manifests={"e-evidence-20261222-infogeometryexpansion-environment-01": dict(
        digest="7894d5e4ba08873ed4571729c5b8235c56b81eb0a1531e850e3db80be7fa848f")},
)


def verify(private, guard):
    doc = breadth.read_inventory(private, guard, DELIVERY, "native-infogeometry-434-inventory", 99057405)
    check(len(doc["records"]) == 4)
    labels = {f"e-screen-infogeometryexpansion{i}-20261222-01" for i in range(4)}
    facts = set()
    for r in doc["records"]:
        guard()
        labels.remove(r["batch"])
        check(r["project"] == "InfoGeometry" and r["origin"] == "nickgou-nuke/info-geometry-lean")
        check(r["source_revision"] == "fe24e350b08fdea04f74c0748ef9fd9417c47529")
        check(r["network_isolated"] and r["source_read_only"] and not r["uses"])
        check(r["compiler"]["release"] == paired90.RELEASE)
        check(pin(encode(r["library_files"])) == r["environment"]["library"])
        check(len(r["library_files"]) == r["environment"]["file_count"] == 117224)
        check(pin(encode(r["build_plan"]) + b"\n") == r["build_plan_sha256"])
        check(pin(r["license_text"].encode()) == r["source_license"])
        notices = r["source_notices"]
        check(not notices["uses"] and pin(notices["text"].encode()) == notices["sha256"])
        check(pin(notices["citation"].encode()) == notices["citation_sha256"])
        lib = set(r["library_files"].values())
        d, a, s = (r[k] for k in ("native_dependency_rights", "native_imports", "source_records"))
        check(len(d) == 266 and d.keys() == a.keys() == s.keys())
        legacy = 0
        for k,v in d.items():
            source = s[k]
            check(v["module"] == k and v["status"] == "candidate" and not v["uses"])
            check(v["path"] == source["upstream_path"] and source["path"] == k.replace(".", "/")+".lean")
            check(v["source_sha256"] == source["sha256"] and not source["uses"])
            check(v["root_grant"] == r["source_license"] and v["root_notice_sha256"] == notices["sha256"])
            check(v["compiled_sha256"] in lib and a[k]["receipt"])
            check(all(m in d for m in v["direct_imports"] if m.startswith("InfoGeometry.")))
            if "rights" in source:
                check(source["rights"] == "candidate" and "imports" in source)
                legacy += 1  # No inference of clear restriction fields on the older schema.
            else:
                check(not any(source[key] for key in ("protected_signal","restriction","provenance","unsafe")))
        check(legacy == 28)
        for path, scope in r["source_scope"].items():
            check(path.endswith(".lean"))
            source = s[path[:-5].replace("/", ".")]
            check(scope == {k:source[k] for k in ("sha256", "upstream_path")})
        facts.add(pin(encode([r["environment"], r["compiler"], d, s])))
    check(not labels and len(facts)==1)
    guard()
    return dict(scopes=4, library_entries=117224, modules=266, candidate_records=238,
                legacy_records=28, evidence=facts.pop(), admitted=0, uses=[])
