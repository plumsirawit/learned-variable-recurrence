"""Match the corrected screening36 compiler inventory, without adopting source scope."""
from . import recovery87 as old
from .digest_offer import check, encode, pin


def verify(p, guard):
    name="e-evidence-20261222-classfieldmemoryrecovery-environment-01"
    cfg=dict(packet="d51e2627be6d83b87277f7f71db63776faaf899a71f0bb3cc57024efa33fab19",manifests={name:dict(digest="756f41ae0aa3949ee38ea4a8f1b98652137c1bd48350026a29d4017f482f5946")})
    doc=old.b.read_inventory(p,guard,cfg,"pruned-native-436-inventory",35959182)
    r,=doc["records"]
    prev=old.inventory(p,guard,3)
    check(r["project"]=="Nyll" and (r["origin"], r["source_revision"]) == old.b.src.PROJECTS["Nyll"][:2])
    check(not any(r[k]["uses"] for k in ("compiler","build_plan","environment")) and not r["uses"])
    check(pin(encode(r["build_plan"]) + b"\n") == r["build_plan_sha256"])
    check(r["compiler"]["release"] == old.b.prior.mc.assets.ARCHIVE)
    check(pin(encode(r["library_files"])) == r["environment"]["library"])
    check(len(r["library_files"]) == r["environment"]["file_count"])
    same={k:r.get(k)==prev[k] for k in ("library_files","environment","compiler","build_plan","source_notices","native_import_closure","required_source_records","source_scope")}
    check(all(same[k] for k in ("library_files", "environment", "compiler", "build_plan", "source_notices")))
    guard()
    return dict(**cfg, library=r["environment"]["library"], files=len(r["library_files"]),
                same_as_classfieldrecovery=same, scope=len(r["source_scope"]), producer="0dc5944",
                admitted=0, uses=[], training_authorization=False)
