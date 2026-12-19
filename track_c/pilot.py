"""Train-only harness-v2 integration. See reports/track_c/INTEGRATION.md."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from time import monotonic as now

import pilot_features as features
import pilot_manifest as manifest
from pilot_slate import cpu_slate, schedules, replay, SEED
from prefix import stopped, sha

ROOT = Path(__file__).resolve().parents[1]


def harness(euler):
    if euler:
        # Relocate machine paths and Lake invocation only in a disposable archive.
        from repl_check import adapt
        scripts = adapt(euler).parent
    else:
        scripts = ROOT / "scripts"
    sys.path.insert(0, str(scripts))
    import m4_search as m
    m.SPEC.update(states="prefix", restart_guard=True, log_fail=True, track="full")
    return m


def emit(stream, obj):
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False), file=stream, flush=True)


class Session:
    """Only accept a prefix handle from a stable transaction. Never use v1 fallback."""
    def __init__(self, m, rel, selected, clocks):
        self.m, self.rel, self.selected, self.clocks = m, rel, selected, clocks
        self.epoch, self.states, self.problem = None, {}, None
        t = now()
        self.r = m.Repl(timeout=10)
        clocks["startup_s"] += now() - t

    def refresh(self):
        if self.epoch == self.r.n_restarts:
            return
        t = now()
        stage = "initial" if self.epoch is None else "between"
        self.m.PREFIX_OK.clear()
        self.states = {}
        try:
            states, self.lines = self.m.file_states_tx(self.r, self.rel, stage, self.selected)
            self.states = {k:v for k,v in states.items() if k in self.m.PREFIX_OK}
            self.problem = None
        except Exception as exc:
            self.problem = repr(exc)
        finally:
            self.epoch = self.r.n_restarts
            self.clocks["setup_s"] += now() - t
            self.clocks["transactions"] += 1

    def root(self, key, feature, probes):
        self.refresh()
        if key not in self.states:
            raise ValueError(self.problem or "no_v2_prefix")
        ps, pos, end = self.states[key]
        if ps is None or (pos, end) != (feature["pos"], feature["end"]):
            raise ValueError(f"span_mismatch {pos} {end}")
        if not probes or probes[-1]["epoch"] != self.epoch:
            t = now()
            response = self.r.tactic(ps, "skip")
            elapsed = now() - t
            probes.append(dict(epoch=self.epoch, s=elapsed, response=response))
            self.clocks["probe_s"] += elapsed
        else:
            response = probes[-1]["response"]
        if self.r.n_restarts != self.epoch or response.get("goals") != [feature["goal"]]:
            raise ValueError("prefix_goal_mismatch_or_restart")
        return ps, pos, end


class Single:
    def __init__(self, proposal):
        self.proposal = proposal

    def sample(self, *args):
        return [(self.proposal["tac"], self.proposal["logp"] or 0.)]


class Meter:
    """Observe the full response and unrounded call cost without changing the search."""
    def __init__(self, repl):
        self.repl = repl
        self.response = None
        self.s = 0.
        self.called = False

    @property
    def n_restarts(self):
        return self.repl.n_restarts

    def tactic(self, ps, tac):
        self.called = True
        t = now()
        try:
            self.response = self.repl.tactic(ps, tac)
            return self.response
        finally:
            self.s = now() - t


def empty(i, reason):
    return dict(id=i, kind=reason, observed=False, called=False, applicable=None,
                progress=None, claimed=False, verified=None, lean_s=0., search_s=0.,
                verification_s=0., feedback=None)


def evaluate(session, key, feature, probes, candidate):
    """Use the public search and verifier with one occurrence at a time, even after a close."""
    m = session.m
    result = empty(candidate["id"], "unavailable")
    try:
        ps, pos, end = session.root(key, feature, probes)
    except Exception as exc:
        result["error"] = repr(exc)
        return result
    tree = {}
    metered = Meter(session.r)
    result.update(epoch=session.epoch, handle=ps)
    t = now()
    try:
        proof, _, _ = m.search(metered, ps, feature["goal"], Single(candidate),
                               dict(track="full", k=1, max_exp=1, log_fail=True), tree)
    except Exception as exc:
        result.update(kind="search_error", error=repr(exc))
        return result
    finally:
        result.update(search_s=now()-t, called=metered.called, lean_s=metered.s,
                      feedback=metered.response, epoch_after=metered.n_restarts,
                      stats=dict(m.STATS))
    if not metered.called:
        result["kind"] = "filtered"
        return result
    if session.epoch != metered.n_restarts:
        result["kind"] = "restart"
        return result
    if tree.get("fails"):
        kind = "error"
    elif tree.get("closer"):
        kind = "closer"
    elif tree.get("others"):
        kind = tree["others"][0]["kind"]
    else:
        kind = "node"
    result.update(kind=kind, observed=True, applicable=kind != "error",
                  progress=kind in ("node", "closer"), claimed=proof is not None)
    if proof is not None:
        t = now()
        try:
            ok, msg = m.verify(session.rel, session.lines, pos, end, proof)
            result.update(verified=ok, verify_log=msg if not ok else "")
        except Exception as exc:
            result.update(observed=False, verify_error=repr(exc))
        finally:
            result.update(verification_s=now()-t)
    return result


def instrument(m, tmp, group, euler, logs):
    rel = group[0]["file"]
    t_file = now()
    clocks = Counter()
    session, problem, found = None, None, {}
    t = now()
    try:
        found, _ = features.extract(m, tmp, rel, {r["decl_line"] for r in group}, euler)
    except Exception as exc:
        problem = repr(exc)
    clocks["sidecar_s"] = now() - t
    if found:
        t = now()
        try:
            session = Session(m, rel, len(group), clocks)
            session.refresh()
        except Exception as exc:
            clocks["startup_s"] = now() - t
            problem = repr(exc)
    records = []
    try:
        for item in group:
            if stopped():
                raise InterruptedError
            line = item["decl_line"]
            f = found.get(line)
            probes = []
            t = now()
            candidates = cpu_slate(f"{rel}:{line}")
            plans = schedules(f["count"]) if f else {}
            planning = now() - t
            clocks["planning_s"] += planning
            base = dict(**item, node=0, feature=f, candidates=candidates, plans=plans,
                        planning_s=planning, generation_s=0., retrieval_s=0.)
            emit(logs["slates"], base)
            outcomes = []
            for candidate in candidates:
                if session is None or f is None:
                    result = empty(candidate["id"], "missing_feature_or_session")
                else:
                    result = evaluate(session, line, f, probes, candidate)
                result["seq"] = 1 + len(outcomes)
                outcomes.append(result)
                clocks["search_s"] += result["search_s"]
                clocks["lean_s"] += result["lean_s"]
                clocks["verification_s"] += result["verification_s"]
                emit(logs["calls"], dict(file=rel, decl_line=line, node=0, **result))
            record = dict(**item, probes=probes, policies=replay(plans, outcomes),
                          complete=all(r["observed"] for r in outcomes))
            emit(logs["results"], record)
            records.append(record)
    finally:
        if session is not None:
            session.r.close()
    clocks["file_s"] = now() - t_file
    emit(logs["files"], dict(file=rel, error=problem, selected=len(group),
                             complete=sum(r["complete"] for r in records), clocks=dict(clocks)))
    print(rel, len(found), len(records), sum(r["complete"] for r in records), problem, flush=True)


LOGS = ("slates", "calls", "results", "setup", "files")


def carry_forward(parent, metadata):
    """One retry for a wholly unavailable sidecar only. No repeat policy calls."""
    from pilot_validate import validate
    summary = json.loads((parent/"summary.json").read_text())
    if ("parent" in summary or any(summary[k] != metadata[k] for k in
            ("manifest", "mode", "seed", "machine", "harness_sha256", "schema"))):
        raise ValueError("incompatible pilot parent")
    for k,v in validate(parent).items():
        if summary[k] != v:
            raise ValueError(f"parent summary mismatch {k}")
    saved = defaultdict(lambda: defaultdict(list))
    for name in LOGS:
        for line in (parent/f"{name}.jsonl").read_text().splitlines():
            row = json.loads(line)
            saved[row["file"]][name].append(row)
    missing = [rel for rel,logs in saved.items() if
               all(r["feature"] is None for r in logs["slates"]) and
               all(not r["called"] and r["kind"] == "missing_feature_or_session" for r in logs["calls"])]
    if not missing:
        raise ValueError("no wholly unobserved file to recover")
    lost = sum(saved.pop(rel)["files"][0]["clocks"]["file_s"] for rel in missing)
    metadata["parent"] = dict(revision=summary["revision"], driver_s=summary["driver_s"],
                              retried=missing, discarded_file_s=lost,
                              summary_sha256=sha((parent/"summary.json").read_text()))
    return saved


def run(out, euler, parent=None):
    from pilot_validate import validate
    t = now()
    if stopped():
        raise InterruptedError
    os.umask(0o077)
    out.mkdir(parents=True, exist_ok=False)
    m = harness(euler)
    items = manifest.select(m.MATHLIB, m.MD.split_of)
    groups = defaultdict(list)
    for row in items:
        groups[row["file"]].append(row)
    version = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    metadata = dict(revision=version, seed=SEED, manifest=manifest.MANIFEST, schema=1,
                    mode="train_prefix_auto", machine="Euler" if euler else "Ribeiro",
                    harness_sha256=sha((ROOT/"scripts/m4_search.py").read_text()))
    saved = carry_forward(parent, metadata) if parent else {}
    (out/"manifest.json").write_text(json.dumps(items, indent=2))
    (out/"run.json").write_text(json.dumps(metadata, indent=2))
    with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
        tmp = Path(folder)
        start = now()
        features.build(m, tmp, euler)
        build_s = now() - start
        logs = {name:stack.enter_context((out/f"{name}.jsonl").open("x"))
                for name in LOGS}
        m.SETUP_F = logs["setup"]
        try:
            for rel, group in groups.items():
                if rel in saved:
                    for name, records in saved[rel].items():
                        for record in records:
                            emit(logs[name], record)
                else:
                    instrument(m, tmp, group, euler, logs)
        finally:
            m.SETUP_F = None
    summary = validate(out)
    summary.update(metadata, build_s=build_s, driver_s=now()-t,
                   child_maxrss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    summary["total_driver_s"] = summary["driver_s"] + metadata.get("parent", {}).get("driver_s", 0.)
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary), flush=True)
    if not summary["complete_roots"] or not summary["verifications"]:
        raise RuntimeError("instrumentation paths not exercised")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--euler", type=Path, help="staged job tree, otherwise use native Ribeiro hooks")
    parser.add_argument("--recover", type=Path, help="completed run with wholly missing sidecar files")
    args = parser.parse_args()
    run(args.out, args.euler, args.recover)
