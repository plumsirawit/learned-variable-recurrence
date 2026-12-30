"""Re-run the bundle's own cold verifier (TheoremSearch._verify, unchanged; only subprocess.run is wrapped to keep
the Lean output) on every distinct (target, found tactic path) that failed cold verification in the C1 / C1b pool
searches, and classify the first error. Private per-item output (mode 600); aggregates via --summarize.
Usage: pe_vfail_recheck.py run ROOT BUNDLE ENV_REPO TC_BIN WORKDIR OUT.jsonl SHARD NSHARDS
       pe_vfail_recheck.py summarize OUT1.jsonl [...]"""
import collections, glob, json, os, re, sys
P4 = ("d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run")
CATS = [("self_reference_termination", r"fail to show termination"),          # family: environment
        ("unknown_identifier_or_constant", r"unknown (identifier|constant)|environment does not contain"),
        ("import_restricted_decl", r"not allowed to be imported"),
        ("kernel_metavariables", r"\(kernel\) declaration has metavariables"),   # family: kernel
        ("unsolved_goals", r"unsolved goals"), ("linarith_failed", r"linarith failed"),   # family: tactic
        ("omega_failed", r"omega could not"), ("simp_failed", r"simp made no progress|simp failed|simp_all|made no progress"),
        ("fun_prop_failed", r"fun_prop"), ("heartbeats_or_timeout", r"heartbeats|deterministic\)? timeout|maxRecDepth|maximum recursion"),
        ("rewrite_failed", r"rewrite|motive is not type correct|did not find instance of the pattern"),
        ("decide_failed", r"decide"), ("ring_or_norm_num_failed", r"ring(_nf)? failed|norm_num"),
        ("type_mismatch", r"type mismatch"), ("failed_to_synthesize", r"failed to synthesize|instance problem is stuck"),  # family: elaboration
        ("invalid_field_or_projection", r"invalid field|invalid projection"),
        ("exact_or_apply_failed", r"\bapply\b|\bexact\b"), ("parse_error", r"unexpected token|expected")]
FAMILY = {"self_reference_termination": "environment", "unknown_identifier_or_constant": "environment",
          "import_restricted_decl": "environment", "kernel_metavariables": "kernel", "timeout_120s": "timeout",
          "unsolved_goals": "tactic", "linarith_failed": "tactic", "omega_failed": "tactic", "simp_failed": "tactic",
          "fun_prop_failed": "tactic", "heartbeats_or_timeout": "tactic", "rewrite_failed": "tactic", "decide_failed": "tactic",
          "ring_or_norm_num_failed": "tactic"}
def cat_of(msg):
    for k, rx in CATS:
        if re.search(rx, msg, re.I):
            return k
    return "other"
mode = sys.argv[1]
if mode == "run":
    root, bundle, env_repo, tc, wd, outp, sh, ns = sys.argv[2:10]; sh, ns = int(sh), int(ns)
    sys.path.insert(0, os.path.join(bundle, "code/evaldev")); sys.path.insert(0, os.path.join(bundle, "code/anc12"))
    import search as S
    W = f"{root}/work"; RES = f"{W}/results"
    T = {}
    for f in (f"{W}/c1/c1_targets_final.jsonl", f"{W}/c1b/targets.jsonl"):
        for l in open(f, encoding="utf-8"):
            t = json.loads(l); T.setdefault((t["rel"], t["decl"]), t["text"])
    items = {}
    for prog, pat in (("c1", "c1_r[12]_{P}*"), ("c1b", "c1b_r[12]_{P}_L4K_*")):
        for P in P4:
            for f in sorted(glob.glob(f"{RES}/{pat.format(P=P)}/shard*.jsonl")):
                for l in open(f):
                    r = json.loads(l)
                    if r.get("solved_at") is None or r.get("verified"):
                        continue
                    k = json.dumps([r["rel"], r["decl"], r["found"]["tactics"]], ensure_ascii=False)
                    it = items.setdefault(k, {"other": r.get("temp_info", {}).get("other_sorries_kept", 0), "uses": collections.Counter()})
                    it["uses"][f"{prog}|{'D8-42M' if P.startswith('d842m') else 'R-LN-21M'}|{r['search_seed']}|{P}"] += 1
    keys = sorted(items)[sh::ns]; os.makedirs(wd, exist_ok=True)
    cap = {}
    real_run = S.subprocess.run
    def run_wrap(*a, **kw):
        p = real_run(*a, **kw); cap["out"] = p.stdout + p.stderr; return p
    S.subprocess.run = run_wrap
    class Fake: pass
    with open(outp, "w", encoding="utf-8") as fo:
        for i, k in enumerate(keys):
            rel, decl, tacs = json.loads(k); fk = Fake(); fk.workdir = wd; fk.tag = f"vr{sh}_{i}"; fk.tc = tc; fk.env_repo = env_repo
            cap.clear()
            v, rc, ne, sw = S.TheoremSearch._verify(fk, T[(rel, decl)], tacs, items[k]["other"])
            out = cap.get("out", "")
            errs = [m.group(1).strip() for m in re.finditer(r": error[^:\n]*:\s*([^\n]*(?:\n(?!\S+:\d+:\d+:)[^\n]*){0,3})", out)]
            j = out.find(": error"); ctx = out[max(0, j - 300):j + 500] if j >= 0 else out[-600:]
            first = errs[0] if errs else ""
            fo.write(json.dumps({"k": k, "uses": items[k]["uses"], "verified_now": v, "rc": rc, "n_err": ne, "sorry": sw,
                                 "cat": ("timeout_120s" if rc == -2 else cat_of(first) if errs else
                                         "no_error_line"), "first": first[:400], "ctx": ctx,
                                 "cats_all": sorted({cat_of(e) for e in errs})}, ensure_ascii=False) + "\n")
            fo.flush()
    os.chmod(outp, 0o600)
    print(json.dumps({"shard": sh, "items": len(keys), "total_distinct": len(items)}))
else:
    agg = collections.defaultdict(collections.Counter); dist = collections.defaultdict(collections.Counter)
    n = 0; now = 0
    for f in sys.argv[2:]:
        for l in open(f, encoding="utf-8"):
            r = json.loads(l); n += 1; now += r["verified_now"]
            if r["cat"] != "timeout_120s":
                r["cat"] = cat_of(r["first"]) if r["first"] else "no_error_line"
            fam = FAMILY.get(r["cat"], "elaboration_other")
            for u, c in r["uses"].items():
                prog, arch = u.split("|")[:2]
                agg[f"{prog}|{arch}"][r["cat"]] += c; agg[f"{prog}|{arch}"]["_searches"] += c
                agg[f"{prog}|{arch}"]["family_" + fam] += c
            for prog_arch in {"|".join(u.split("|")[:2]) for u in r["uses"]}:
                dist[prog_arch][r["cat"]] += 1; dist[prog_arch]["_distinct"] += 1; dist[prog_arch]["family_" + fam] += 1
    print(json.dumps({"distinct_items": n, "verified_on_recheck": now,
                      "by_search": {k: dict(sorted(v.items())) for k, v in sorted(agg.items())},
                      "by_distinct_proof": {k: dict(sorted(v.items())) for k, v in sorted(dist.items())}}, indent=1))
