"""Read pinned Science JSON data only. Compare all six fresh initializations."""
import hashlib
import json
import random
import subprocess

from ..cpu_budget import require
from .limits import check
from .model import SHAPES, Policy, depth, torch

PIN = "0954f4e6f1ab46250ab64abdf764fece1bf6ac3b09c040b0160dc3a8f8a996cf"


def verify():
    ref = json.loads(subprocess.check_output([
        "git", "show", PIN + ":reports/science_v2/programme_c/reference.json"]))
    require(set(ref["arms"]) == set(SHAPES))
    for seed in (1,2):
        seq = ref[f"rln_depth_sequence_seed{seed}"]
        rng = random.Random(seed+1000)
        require(len(seq) == 24 and seq == [depth(rng) for _ in seq])
    results = {}
    for arm,(d,h,f,n) in SHAPES.items():
        check()
        target = ref["arms"][arm]
        sp = target["spec"]
        require((sp["d"],sp["h"],sp["ffn"],target["unique_blocks"]) == (d,h,f,n))
        if arm.startswith("R-"):
            require(sp["loop"] == dict(pre=1,core=2,coda=1,r=3,ln=True))
        if arm.startswith("G"):
            require(sp["gmask"] == dict(band=16))
        torch.manual_seed(target["init_seed"])
        m = Policy(arm, {i:i+4 for i in range(433)})
        require(sum(p.numel() for p in m.parameters()) == target["n_params"])
        digest = hashlib.sha256()
        for v in m.state_dict().values():
            digest.update(v.detach().contiguous().numpy())
        results[arm] = dict(init_match=digest.hexdigest() == target["init_sha256"],
                            n=target["n_params"], init=digest.hexdigest())
        del m
    return dict(science=PIN, torch=torch.__version__, reference_torch=ref["torch"],
                reference_goal=ref["shared"]["goal_max_chars"], depth_draws_matched=48, results=results)
