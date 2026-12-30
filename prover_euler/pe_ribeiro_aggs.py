"""Aggregates for Ribeiro's EI review (director, 30 Dec), CPU only, from C1 / C1b data already held. Stdlib only.
Aggregates on stdout (safe for git); nothing per item is printed.
 overlap : self pairs vs the human v0.3.2 pair occurrences (anc12 rows.jsonl; split "train" and all splits):
           exact = same goal list and same stripped tactic; goal = same goal list; main = same first goal.
 unique  : pairs, unique goal lists, unique stripped tactics per parent and round (+ new vs the previous round).
 solved  : per parent and round, targets verified >= 1, split into new vs repeat (verified in the previous round);
           verified searches whose tactic sequence repeats one verified in the previous round vs new sequences;
           distinct verified sequences within the round.
 vfail   : cold-verification failures (solved in the REPL, rejected by the full-file check) by architecture and
           programme, by the harness's recorded outcome (rc -2 = 120 s timeout; rc != 0 with error lines; sorry count).
Usage: pe_ribeiro_aggs.py ROOT"""
import collections, glob, hashlib, json, sys
root = sys.argv[1]; W = f"{root}/work"; RES = f"{W}/results"
P4 = ("d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run")
ARCH = lambda p: "D8-42M" if p.startswith("d842m") else "R-LN-21M"
h = lambda s: hashlib.blake2b(s.encode("utf-8"), digest_size=12).digest()
gk = lambda g: h("\x1e".join(g)); mk = lambda g: h(g[0] if g else ""); ek = lambda g, t: h("\x1e".join(g) + "\x1f" + t.strip())
H = {s: {"exact": set(), "goal": set(), "main": set()} for s in ("train", "all")}
n_rows = collections.Counter()
for l in open(f"{W}/anc12/rows.jsonl", encoding="utf-8"):
    r = json.loads(l); n_rows[r["s"]] += 1
    ks = {"exact": ek(r["g"], r["t"]), "goal": gk(r["g"]), "main": mk(r["g"])}
    for s in (("train", "all") if r["s"] == "train" else ("all",)):
        for k, v in ks.items():
            H[s][k].add(v)
out = {"human_rows": dict(n_rows), "human_unique": {s: {k: len(v) for k, v in d.items()} for s, d in H.items()}}
def pairs(f): return [json.loads(l) for l in open(f, encoding="utf-8")]
def pk(p): return json.dumps([p["g"], p["t"]], ensure_ascii=False)
# ---------------- overlap + unique ----------------
ov, un = {}, {}
for prog in ("c1", "c1b"):
    for P in P4:
        r1 = pairs(f"{W}/{prog}/pairs_r1_{P}.jsonl"); r2 = pairs(f"{W}/{prog}/pairs_r2_{P}.jsonl")
        k1 = {pk(p) for p in r1}
        sets = {"r1": r1, "r2_set": r2, "r2_new_vs_r1": [p for p in r2 if pk(p) not in k1]}
        for name, ps in sets.items():
            row = {"pairs": len(ps)}
            for s in ("train", "all"):
                row[s] = {"exact": sum(ek(p["g"], p["t"]) in H[s]["exact"] for p in ps),
                          "goal": sum(gk(p["g"]) in H[s]["goal"] for p in ps),
                          "main": sum(mk(p["g"]) in H[s]["main"] for p in ps)}
            ov.setdefault(prog, {}).setdefault(name, {})[P] = row
        g1 = {gk(p["g"]) for p in r1}; t1 = {p["t"].strip() for p in r1}
        g2 = {gk(p["g"]) for p in r2}; t2 = {p["t"].strip() for p in r2}
        un.setdefault(prog, {})[P] = {"r1": {"pairs": len(r1), "unique_goals": len(g1), "unique_tactics": len(t1)},
                                      "r2_set": {"pairs": len(r2), "unique_goals": len(g2), "unique_tactics": len(t2),
                                                 "goals_not_in_r1": len(g2 - g1), "tactics_not_in_r1": len(t2 - t1)}}
for prog, d in ov.items():
    for name, per in d.items():
        tot = {"pairs": sum(v["pairs"] for v in per.values())}
        for s in ("train", "all"):
            tot[s] = {k: sum(v[s][k] for v in per.values()) for k in ("exact", "goal", "main")}
        per["pooled"] = tot
out["overlap"] = ov; out["unique"] = un
out["unique_note"] = "c1b r2_set = union of rounds 1+2 (the prereg's round-2 training set); c1 r2_set = C1's round-2 file as used"
# ---------------- search records ----------------
def records(globs):
    seen, rs, dup = set(), [], 0
    for g in globs:
        for f in sorted(glob.glob(g)):
            for l in open(f):
                r = json.loads(l); k = (r["rel"], r["decl"], r["search_seed"])
                if k in seen:
                    dup += 1; continue
                seen.add(k); rs.append(r)
    return rs, dup
REC = {}
for P in P4:
    REC[("c1", 1, P)] = records([f"{RES}/c1_r1_{P}/shard*.jsonl", f"{RES}/c1_r1_{P}_*/shard*.jsonl"])
    REC[("c1", 2, P)] = records([f"{RES}/c1_r2_{P}_*/shard*.jsonl"])
    for R in (1, 2):
        REC[("c1b", R, P)] = records([f"{RES}/c1b_r{R}_{P}_L4K_*/shard*.jsonl"])
sol = {}
for prog in ("c1", "c1b"):
    for P in P4:
        prev_t, prev_seq = set(), set()
        for R in (1, 2):
            rs, dup = REC[(prog, R, P)]
            ver = [r for r in rs if r.get("verified")]
            vt = {(r["rel"], r["decl"]) for r in ver}
            seqs = [((r["rel"], r["decl"]), tuple(r["found"]["tactics"])) for r in ver]
            row = {"searches": len(rs), "duplicate_records_skipped": dup, "targets": len({(r["rel"], r["decl"]) for r in rs}),
                   "verified_searches": len(ver), "targets_verified": len(vt),
                   "distinct_verified_sequences": len(set(seqs))}
            if R == 2:
                row["targets_new_vs_r1"] = len(vt - prev_t); row["targets_repeat_of_r1"] = len(vt & prev_t)
                row["targets_lost_vs_r1"] = len(prev_t - vt)
                row["verified_searches_sequence_seen_in_r1"] = sum(s in prev_seq for s in seqs)
                row["verified_searches_new_sequence_on_repeat_target"] = sum(s not in prev_seq and s[0] in prev_t for s in seqs)
                row["verified_searches_on_new_target"] = sum(s[0] not in prev_t for s in seqs)
            sol.setdefault(prog, {}).setdefault(P, {})[f"r{R}"] = row
            prev_t, prev_seq = vt, set(seqs)
out["solved"] = sol
out["solved_note"] = "c1b r1 = parent searches, r2 = round-1 student searches; same 452 targets x 4 seeds per round"
# ---------------- verification failures (recorded outcome) ----------------
vf = {}
for (prog, R, P), (rs, _) in REC.items():
    c = vf.setdefault(prog, {}).setdefault(ARCH(P), collections.Counter())
    for r in rs:
        if r.get("solved_at") is None:
            continue
        c["solved_in_repl"] += 1
        if r.get("verified"):
            c["verified"] += 1; continue
        rc, ne, sw = r.get("verify_rc"), r.get("verify_errors"), r.get("verify_sorry_warnings")
        other = r.get("temp_info", {}).get("other_sorries_kept", 0)
        if rc == -2: k = "timeout_120s"
        elif ne and ne > 0: k = "error_lines"
        elif rc not in (0, None): k = "nonzero_rc_no_error_line"
        elif sw is not None and sw != other: k = "sorry_count_mismatch"
        else: k = "other"
        c["fail_" + k] += 1
        c["fail_total"] += 1
        c["fail_proof_len_1"] += len(r["found"]["tactics"]) == 1
out["vfail_recorded"] = {p: {a: dict(sorted(c.items())) for a, c in d.items()} for p, d in vf.items()}
print(json.dumps(out, indent=1))
