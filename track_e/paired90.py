"""Preflight two roles against the frozen 34/35 positive rosters. No replay grants."""
from .digest_offer import check, encode, pin
from . import breadth

SCOPES = [
    [
        "geometrymemoryrecovery",
        34,
        107,
        "d235f5b668aeadabcdd7e9981cbf8828178edade078f1ca082246dbfe62f8a1c",
        "adb8921a25293f8692d14de04c21afd27f58580686f4808d5184caa5e26aad92",
        "800c340678d7f6f63009ed16d808347b78d6a18864a78e134fc70ef5b5ed1a14",
        "5e4fa08a9371b2507de44207307f29f29ccfd8b2"
    ],
    [
        "differentialadditional",
        35,
        108,
        "8325a8fca99a8e239b89bdfeaa47677171a9207ab3c7d60b86d9ba807d4bfb8b",
        "feabff0d25ae30285b343b85245a87f2b576c320ea5e2e690f29c1878496b70d",
        "47cc82e75e1faf21dcb5b21484b0855b8c61820b93943a05e8806b583d724f88",
        "15df88264c376a8ab9a71eb197a063f8015ebe96"
    ],
    [
        "infogeometrypilot",
        35,
        109,
        "8325a8fca99a8e239b89bdfeaa47677171a9207ab3c7d60b86d9ba807d4bfb8b",
        "12fae5cda66532272c9df5a260bfa1b39b699b0884e4becb9441227d27ef5a42",
        "7bfc99e8c4cd214a4f650a334d97bc2faea09212f58b5e8d6678d507bf2b87a0",
        "15df88264c376a8ab9a71eb197a063f8015ebe96"
    ]
]
INFO = dict(
    packet="14beba101a8d4e05963860926e3a60a4d91b22ed922577d3fe107df63acb2efb",
    manifests={"e-evidence-20261222-infogeometrypilot-environment-01": dict(
        digest="fb492a4c92a879c208350ed4bc2f254e2e77a3eb9fb03c5618fa5eb61dc3eba1")},
)
RELEASE = "47bf4bbd78f70c2e9670598ab7124d92b6efb7330ff33e5fbb4030f6fd72e4e4"


def info(private, guard, scope, env):
    check(scope == SCOPES[2])
    doc = breadth.read_inventory(private, guard, INFO, "native-infogeometry-434-inventory", 38636807)
    (rec,) = doc["records"]
    check(rec["project"] == "InfoGeometry" and rec["origin"] == "nickgou-nuke/info-geometry-lean")
    check(rec["source_revision"] == "fe24e350b08fdea04f74c0748ef9fd9417c47529")
    check(rec["network_isolated"] and rec["source_read_only"] and not rec["uses"])
    check(env == [rec["compiler"], rec["environment"]])
    check(env[0]["release"] == RELEASE and not any(e["uses"] for e in env))
    check(pin(encode(env[0])) == "1292e84bff1ae205f44cc1bb928f4d1c4369bb1c8ec9445e72eec87ddd1ec39e")
    check(pin(encode(env[1])) == "551c5f267986a65a04321a4d88221a2e6b445f5baadc95fb651363b3bffcfbb9")
    check(pin(encode(rec["library_files"])) == env[1]["library"])
    check(len(rec["library_files"]) == env[1]["file_count"] == 116034)
    check(pin(encode(rec["build_plan"]) + b"\n") == rec["build_plan_sha256"])
    guard()
