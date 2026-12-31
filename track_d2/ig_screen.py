"""One bounded stage per job. No raw data in screening or grants in this runner."""
import json
import os
import sys
from .cpu_budget import reserve
from .custody.external import POLICY, AMENDMENT
from .custody_run import run, Z, private
from .ig_review import LABELS
from .native87 import guard
from .selection_register import event
from .shards import require


def screen(i):
    label = LABELS[i]
    run("intake", label+"_a", label)
    guard()
    run("compare", label+"_result", "protected_e", label+"_a", "contest_b")
    _, _, r, _ = event(label+"_result")
    require(r["reference_policy"] == POLICY and r["audit_families"] == min(300,r["negative_families"]))
    require(sum(r["counts"].values()) == 1269+(i==0))


def select(suffix):
    previous = json.loads(private(Z/"audit/ninety_a.end").read_bytes())["args"]
    name = "ninetyone_"+suffix
    run("selection", name, *previous, *(label+"_result" for label in LABELS))
    _, _, r, _ = event(name)
    require(r["amendment"] == AMENDMENT)


if __name__ == "__main__":
    os.umask(0o077)
    which, = sys.argv[1:]
    require(which in ("0","1","2","3","a","b"))
    with reserve("eo_igscreen"+which, 190, 2):
        guard()
        if which.isdigit():
            screen(int(which))
        else:
            select(which)
        guard()
