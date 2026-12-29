"""Print exactly one P1-compatible fit or shard configuration."""
import argparse
import json


def fit(arm, seed, profile=False):
    return dict(name=f"r1_{arm}_s{seed}" + ("_profile" if profile else ""),
                seed=seed, view="all", bs=64, steps=59852, track="auto", warmup=1000,
                eval_every=5000, goal_max=1200, device="cuda", vram_frac=0.9,
                d=640, h=10, ffn=2816, lr=3e-4, compile=True, apps_per_mb=16, mb_sort=4,
                profile=profile, loop=dict(pre=1, core=2, coda=1, r=3, ln=True,
                                           rand=False, untied=arm == "untied"))


def search(name, shard, root):
    # These are isolated namespace mount points used by the upstream scripts.
    if not root:
        raise ValueError("supply --root for the isolated Pilot 1 namespace")
    return dict(policy=f"{root}/learnpilots/runs/{name}", track="auto", thms="dev_theorems.jsonl",
                only=f"{root}/mathlib_ds/p2_dev800.jsonl", files=100000, seed=0, shard=shard,
                nshards=5, k=8, temp=1.0, max_exp=1000000, max_calls=160, max_s=600,
                tac_timeout=10, states="prefix", restart_guard=True, reexpand=2.0, sample_seed=11,
                goal_sep="\n", kv=True, log_root=True, name=name, out=f"{root}/learnpilots/search/{name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=("tied", "untied"))
    ap.add_argument("seed", type=int, choices=(1, 2))
    ap.add_argument("--root")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--profile", action="store_true")
    mode.add_argument("--shard", type=int, choices=range(5))
    a = ap.parse_args()
    s = fit(a.arm, a.seed, a.profile)
    print(json.dumps(s if a.shard is None else search(s["name"], a.shard, a.root)))
