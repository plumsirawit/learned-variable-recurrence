"""4.37 re-baseline aggregates (Dante's answers a-c). Per checkpoint: miniF2F Valid verified on 4.37 vs the 4.24
cell (parents: rescore_<parent>, equal to Zahedi's wave-1 Valid seed-41 cells; students/controls: c1b_primary_r2_*),
the paired item changes, and dev-panel verified out of 692. Port parity: the bundle-body run on the 50-target sample
vs the port's run on the same targets (call by call, from the log_fail records). abortTactic share over all E
replies. Aggregates only.
  python3 -I pe_rb437_analyze.py RESULTS_DIR OUT.json
"""
import collections, glob, json, os, sys

R, out = sys.argv[1:3]
PARENTS = ["d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run"]
ARCH = {"d842m": "D8-42M", "rln21m": "R-LN-21M"}


def load(d):
    rs = {}
    for p in glob.glob(os.path.join(R, d, "shard*.jsonl")):
        for l in open(p):
            r = json.loads(l); rs[r["rel"]] = r
    return rs


def ver(rs): return sum(bool(r.get("verified")) for r in rs.values())


rows, E = [], collections.Counter()
for p in PARENTS:
    for kind, ref in (("parent", f"rescore_{p}"), ("student", f"c1b_primary_r2_student_{p}"),
                      ("control", f"c1b_primary_r2_control_{p}")):
        lab = p if kind == "parent" else f"r2_{kind}_{p}"
        a, b, dv = load(ref), load(f"rb437_valid_{lab}"), load(f"rb437_dev_{lab}")
        common = set(a) & set(b)
        gain = sum(bool(b[k].get("verified")) and not a[k].get("verified") for k in common)
        loss = sum(bool(a[k].get("verified")) and not b[k].get("verified") for k in common)
        for rs in (b, dv):
            for r in rs.values():
                for c in r.get("fail_log", {}).get("calls", []):
                    if c["status"] == "E":
                        E["E"] += 1; e = c.get("err") or ""
                        E["abort_only"] += "abortTactic" in e; E["replay"] += e.startswith("[replay]"); E["empty"] += not e
        rows.append({"arch": ARCH[p.split("_")[0]], "seed": p.split("_")[1], "kind": kind,
                     "valid_n_424": len(a), "valid_ver_424": ver(a), "valid_n_437": len(b), "valid_ver_437": ver(b),
                     "valid_delta": ver(b) - ver(a), "valid_gain": gain, "valid_loss": loss,
                     "valid_solved_437": sum(r.get("solved_at") is not None for r in b.values()),
                     "valid_vfail_437": sum(r.get("solved_at") is not None and not r.get("verified") for r in b.values()),
                     "valid_errors_437": sum(r.get("errors", 0) > 0 for r in b.values()),
                     "dev_n": len(dv), "dev_ver": ver(dv),
                     "dev_vfail": sum(r.get("solved_at") is not None and not r.get("verified") for r in dv.values()),
                     "dev_errors": sum(r.get("errors", 0) > 0 for r in dv.values())})

# port parity on the fixed 50-target sample
pb, pp = load("rb437_parity_bundle_d842m_s1_run"), load("rb437_valid_d842m_s1_run")
par = collections.Counter()
for k in pb:
    if k not in pp: par["missing_in_port"] += 1; continue
    cb = [(c["goal"], c["tactic"], c["status"]) for c in pb[k].get("fail_log", {}).get("calls", [])]
    cp = [(c["goal"], c["tactic"], c["status"]) for c in pp[k].get("fail_log", {}).get("calls", [])]
    par["targets"] += 1; par["calls_bundle"] += len(cb); par["calls_port"] += len(cp)
    par["call_sequences_identical"] += cb == cp
    par["solved_same"] += (pb[k].get("solved_at") == pp[k].get("solved_at"))
    par["verified_same"] += (bool(pb[k].get("verified")) == bool(pp[k].get("verified")))
    par["bundle_E_with_text"] += sum(bool(c.get("err")) for c in pb[k].get("fail_log", {}).get("calls", []) if c["status"] == "E")
par["verified_bundle"] = ver(pb); par["verified_port_same50"] = sum(bool(pp[k].get("verified")) for k in pb if k in pp)
res = {"rows": rows, "error_text": dict(E), "port_parity_50": dict(par)}
json.dump(res, open(out, "w"), indent=1)
for r in rows:
    print(f'{r["arch"]:9s} {r["seed"]} {r["kind"]:8s} valid 4.24 {r["valid_ver_424"]:3d}/{r["valid_n_424"]} -> 4.37 '
          f'{r["valid_ver_437"]:3d}/{r["valid_n_437"]} (d {r["valid_delta"]:+d}; +{r["valid_gain"]} -{r["valid_loss"]}; '
          f'vfail {r["valid_vfail_437"]}, err {r["valid_errors_437"]})   dev {r["dev_ver"]:3d}/{r["dev_n"]} '
          f'(vfail {r["dev_vfail"]}, err {r["dev_errors"]})')
print("ERRTEXT", json.dumps(dict(E))); print("PARITY50", json.dumps(dict(par)))
