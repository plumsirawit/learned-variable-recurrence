"""Launch a single offline, CPU-only custody job. Never print worker payloads."""

import os
from pathlib import Path
import re
import subprocess
import sys
import time
import shutil
import json
from .isolated import BWRAP, PIN, LEAN, TOOLCHAIN, LIBS
from .night import ROOT, runtime, OUT
from .guard import check
from .corpus import sha
from .frontier import inputs, MANIFEST

Z = ROOT.parent / "lvr-screen-private"
APP = Path(__file__).resolve().with_name("custody")


def active():
    check()
    if (
        any(p.exists() for p in [ROOT / "REVOKED", OUT / "STOP", Z / "STOP"])
        or shutil.disk_usage(ROOT).free < 150 * 2**30
    ):
        raise RuntimeError("stopped")


def private(p):
    if p.resolve() != p or p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise ValueError("private custody required")
    return p


def run(task, label, *args):
    os.umask(0o077)
    active()
    runtime()
    if sha(BWRAP) != PIN or not all(
        re.fullmatch("[a-z][a-z0-9_]{0,48}", a) for a in (label, *args)
    ):
        raise ValueError("guard")
    private(Z)
    private(Z / "audit")
    private(Z / "work")
    dest = Z / "work" / label
    dest.mkdir()
    key = Z / "key"
    if not key.exists():
        with key.open("xb") as f:
            f.write(os.urandom(32))
    mounts = [(APP, "/app"), (private(key), "/key")]
    if task in ("fixture", "prepare", "contest", "synthetic", "definitions"):
        mounts.extend([(private(Z / "build"), "/build")])
        mounts.extend((s, s) for s in LIBS.split(":") if Path(s).is_dir())
    if task == "contest":
        mounts.append((private(Z / "inputs"), "/input"))
    elif task == "prepare":
        file = dest / "positive"
        file.write_text(json.dumps(inputs(MANIFEST)))
        mounts.extend(
            [(private(Z / "inputs"), "/input"), (ROOT / "ready/runtime/.git", "/math.git")]
        )
    elif task == "compare" and len(args) == 3:
        mounts.append((private(Z / "build" / "overlap.so"), "/kernel.so"))
        for a, who in zip(args, ("/index", "/candidates", "/extra")):
            folder = private(Z / "work" / a)
            audit = json.loads((Z / "audit" / (a + ".end")).read_bytes())
            if audit["exit"] != 0 or audit["receipt"] != sha(folder / "receipt.json"):
                raise ValueError("incomplete")
            names = {
                "/index": ["types", "surface"],
                "/candidates": ["members"],
                "/extra": ["prefixes"],
            }[who]
            for n in names + ["receipt.json"]:
                mounts.append((private(folder / n), who + "/" + n))
    elif task in ("h9", "reference_review", "reuse"):
        from .h9_audit import sources
        if list(args) != sources():
            raise ValueError("fixed audit cohort")
        mounts = [(APP, "/app")]  # no key, raw source, model, or generator

        def verified_folder(name, kind):
            f = private(Z / "work" / name)
            a = json.loads(private(Z / "audit" / (name + ".end")).read_bytes())
            if a["exit"] or a["task"] != kind or sha(private(f / "receipt.json")) != a["receipt"]:
                raise ValueError("unverified audit input")
            return f, a

        for i, name in enumerate(args):
            f, a = verified_folder(name, "compare")
            if a["args"] != ["protected_e", name.removesuffix("_result") + "_a", "contest_b"]:
                raise ValueError("wrong input")
            for item in ("receipt.json", "dispositions", "referrals"):
                mounts.append((private(f / item), f"/batch{i}/" + item))
            c, _ = verified_folder(a["args"][1], "intake")
            mounts.extend([(private(c / "receipt.json"), f"/batch{i}/input.json"),
                           (private(c / "members"), f"/batch{i}/members")])
        inventories = [("protected_e", "prepare", ["surface", "types"]),
                       ("contest_b", "contest", ["prefixes"])]
        if task == "reuse":
            from .h9_reuse import prior_mounts
            mounts.extend(prior_mounts(label))
        if task == "reference_review":
            if not re.fullmatch("h9refs[0-9]+", label):
                raise ValueError("review label")
            mounts.append((private(Z / "accepted" / label), "/positions"))
            inventories = []
        for name, kind, files in inventories:
            f, _ = verified_folder(name, kind)
            for item in ["receipt.json", *files]:
                mounts.append((private(f / item), "/" + kind + "/" + item))
    elif task == "selection" and len(args) >= 3:
        tags = ["base", "init", "range"] + ["additional" + str(i) for i in range(len(args) - 3)]
        if len(args) > 114:
            from .custody.external import AMENDMENT
            prev = private(Z / "audit/ninety_a.end")
            if (sha(prev) != "e099f38e97e36d89211c8dd19d670210fd0c4c714096d81e8026d4675c827525"
                    or list(args[:114]) != json.loads(prev.read_bytes())["args"]):
                raise ValueError("unbound prefix")
            supplement = private(Z / "work/h9reuse1")
            if sha(private(supplement / "receipt.json")) != AMENDMENT:
                raise ValueError("unbound supplement")
            for file in ["receipt.json", *(f"positive{i}.json" for i in range(8))]:
                mounts.append((private(supplement / file), "/amendment/" + file))
        (dest / "tags").write_bytes(json.dumps(tags).encode())
        for label0, who in zip(args, tags):
            audit = json.loads((Z / "audit" / (label0 + ".end")).read_bytes())
            folder = private(Z / "work" / label0)
            if (
                audit["task"] != "compare"
                or audit["exit"] != 0
                or audit["receipt"] != sha(folder / "receipt.json")
            ):
                raise ValueError("incomplete")
            candidate = private(Z / "work" / audit["args"][1])
            for n in ["receipt.json", "dispositions"]:
                mounts.append((private(folder / n), "/" + who + "/" + n))
            mounts.append((private(candidate / "members"), "/" + who + "/members"))
            mounts.append((private(candidate / "receipt.json"), "/" + who + "/input.json"))
    elif task == "definition_tokens":
        registered = {
            ("alpha",): ("definition84.json", "9aa671d50709ce12e571f2b9f2711561b77a094aa10ac346b6553377f62a724d"),
            ("foundation",): ("definition81.json","2daa4bfe7ed1062ae836a1a11779843ec557221e3b53a6765ddd93c9e1dfe1b5"),
            ("recovered",): ("definition76.json","5949dbab62335c69f9cd26c537fd7f7fe5d9cfcdb113f54e6ae7168aceda5736"),
            ("geometry",): ("definition75.json","b068149e26390a1c96b419cef380d7835620e55358a90171b41683e39cffc27c"),
            (): ("definition65.json", "a5ff8e09dea94bd14374d5dfd7c36355c125762964337777369d0d0d36498039"),
            ("yesmeta",): ("definition73.json", "a6a4abe8098dfeb50212009801a57e208add908053a6853f80fc832653718d9d"),
            ("expanded",): ("definition74.json", "30433ced13dd33abcbc7dd3b827dae994cd1edbf223ed9061ee3b74708cb03f9"),
        }
        if args not in registered:
            raise ValueError("unregistered definition scope")
        filename, digest = registered[args]
        projection = private(Z / "accepted" / filename)
        if sha(projection) != digest:
            raise ValueError("definition projection")
        mounts.append((projection, "/definitions"))
    elif task == "definitions" and not args:
        mounts.append((private(Z / "accepted" / "definition64.json"), "/definitions"))
    elif task == "synthetic" and not args:
        mounts.extend([(private(Z / "accepted" / "synthetic.json"), "/heads"), (LEAN, str(LEAN))])
    elif task == "recheck" and not args:
        mounts.append((private(Z / "accepted" / "v6links"), "/offer"))
    elif task == "intake" and len(args) == 1:
        mounts.append((private(Z / "accepted" / args[0]), "/offer"))
        mounts.append((ROOT.parent / "lvr-track-e/track_e/digest_offer.py", "/loader.py"))
    elif task != "fixture":
        raise ValueError("task")
    command = [
        "/usr/bin/prlimit",
        "--core=0",
        "--cpu=5400",
        "--as=68719476736",
        "--",
        str(BWRAP),
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--tmpfs",
        "/tmp",
    ]
    for src, target in [("/usr", "/usr"), ("/lib", "/lib"), ("/lib64", "/lib64"), *mounts]:
        command += ["--ro-bind", str(src), str(target)]
    command += [
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--bind",
        str(dest),
        "/out",
        "--chdir",
        "/out",
        "--remount-ro",
        "/",
    ]
    for k, v in dict(
        PATH="/usr/bin",
        HOME="/tmp",
        LEAN_SYSROOT=str(TOOLCHAIN),
        LEAN_PATH=LIBS,
        LEAN_NUM_THREADS="2",
        GIT_CONFIG_NOSYSTEM="1",
    ).items():
        command += ["--setenv", k, v]
    command += ["--", "/usr/bin/python3", "-I", "-B", "-S", "/app/" + task + ".py"]
    audit = Z / "audit" / (label + ".json")
    data = dict(
        task=task,
        args=args,
        started=time.time(),
        host=sha(Path(__file__)),
        lean=sha(LEAN),
        code={p.name: sha(p) for p in sorted(APP.iterdir()) if p.is_file()},
        tools={p.name: sha(p) for p in (Z / "build").iterdir() if p.is_file()},
        manual_pairs=0,
        scoring=False,
        student=False,
    )
    audit.write_text(json.dumps(data, sort_keys=True))
    with (dest / "diagnostics").open("xb") as log, subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        env={"PATH": "/usr/bin:/bin"},
    ) as worker:
        try:
            while worker.poll() is None:
                active()
                if task == "reuse":
                    from .native87 import guard
                    guard()
                if time.time() - data["started"] > 5400 or (Z / "STOP").exists():
                    raise RuntimeError("stop")
                time.sleep(1)
        finally:
            if worker.poll() is None:
                worker.kill()
            data.update(exit=worker.wait(), ended=time.time())
            if (dest / "receipt.json").is_file():
                data["receipt"] = sha(dest / "receipt.json")
            audit.with_suffix(".end").write_text(json.dumps(data, sort_keys=True))
    print(task, label, data["exit"], "receipt" in data)
    if data["exit"] or "receipt" not in data:
        raise SystemExit(1)


if __name__ == "__main__":
    run(*sys.argv[1:])
