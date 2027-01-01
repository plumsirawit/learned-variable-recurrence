"""January data audit + auxiliary tables (Eigen's note section 3.1). CPU Slurm job; private outputs, aggregate JSON.
  python jaudit.py V06_ROOT DEVPANEL_TARGETS.jsonl AUX_DIR WEIGHTS_IN.json NPROC [OVERLAY_DIR]
OVERLAY_DIR (optional): v0.6.1 hygiene/holdout overlay; rows flagged with any of jdata.EXCL_FLAGS are excluded in passes 1-2
(data columns of the same names are honoured when present, so v0.6.1 needs no overlay).
Pass 0: problem_cluster_id sets per config -> cross-config Numina holdout = numina clusters present in any other config.
Pass 1: family sizes after exclusions (holdout, dev bucket, duplicate helpers); computational_certs original sizes.
Pass 2: per row: projection status, collisions, tactic-identifier survival, supervised/processed characters (unweighted and
        sqrt-family weighted), length histogram, char counts for the vocabulary (1/40 sample), dev-bucket rows.
Writes AUX_DIR/{excl_clusters.json, fam_<cfg>.pkl, certs_orig.pkl, vocab.json, dev.jsonl, weights.json, audit.json,
counts.json}. counts.json: per config, trainable rows after all exclusions and their tactic+EOS characters, total and
deduplicated on the exact (ordered goals_before, tactic) pair (for scripts/source_mix.py cap checks)."""
import collections
import json
import math
import os
import pickle
import random
import sys
from multiprocessing import Pool

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jdata as J  # noqa: E402

root, devtargets, aux, win, nproc = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
OVL = sys.argv[6] if len(sys.argv) > 6 else None


def ovl_rows(c, f):
    """row_in_shard set of overlay-flagged rows of shard f (empty without overlay)."""
    if not OVL or not os.path.exists(os.path.join(OVL, f"{c}.parquet")):
        return set()
    rel = J.rel_source_path(root, f)
    t = pq.read_table(os.path.join(OVL, f"{c}.parquet"), filters=[("source_path", "=", rel)]).to_pydict()
    return {t["row_in_shard"][i] for i in range(len(t["row_in_shard"])) if any(t[k][i] for k in J.EXCL_FLAGS if k in t)}


def flag_cols(names):
    return [k for k in J.EXCL_FLAGS if k in names]
os.makedirs(aux, exist_ok=True); os.chmod(aux, 0o700)
CFGS = J.permissive_configs(root)
ALL_LINEAGE = [c for c in CFGS if c != "mathlib"] + ["nemotron_cc_by_sa"]   # cluster sets only; sa rows never trained
print("CONFIGS", len(CFGS), CFGS, flush=True)


def files_any(c):
    import glob
    return sorted(glob.glob(os.path.join(root, "data", c, "freeze-01", "train*.parquet")))


def p0(args):
    c, f = args
    return c, set(pq.read_table(f, columns=["problem_cluster_id"])["problem_cluster_id"].unique().to_pylist())


def p1(args):
    c, f, excl = args
    names = pq.ParquetFile(f).schema_arrow.names
    fl = flag_cols(names)
    cols = [x for x in ("family_id", "problem_cluster_id", "is_duplicate_helper", "original_family_size", "tactic", "goals_before") if x in names] + fl
    t = pq.read_table(f, columns=cols).to_pydict()
    ov = ovl_rows(c, f)
    fam = collections.Counter(); orig = {}
    ex = collections.Counter()
    for i in range(len(t[cols[0]])):
        tac = (t["tactic"][i] or "").strip()
        if not tac or not t["goals_before"][i] or len(tac) > 192: ex["empty_or_gt192"] += 1; continue
        if i in ov or any(t[k][i] for k in fl): ex["overlay_flag"] += 1; continue
        cl = t["problem_cluster_id"][i]
        if cl in excl: ex["holdout579"] += 1; continue
        if J.in_dev_bucket(cl): ex["dev_bucket"] += 1; continue
        if t["is_duplicate_helper"][i]: ex["dup_helper"] += 1; continue
        fam[t["family_id"][i]] += 1
        if "original_family_size" in t: orig[t["family_id"][i]] = t["original_family_size"][i]
    return c, fam, orig, ex


def p2(args):
    c, f, excl, famw = args          # famw: callable data (dict) -> weight per family
    pf = pq.ParquetFile(f); names = pf.schema_arrow.names
    fl = flag_cols(names)
    cols = [x for x in J.COLS if x in names] + fl
    ov = ovl_rows(c, f); off = 0
    uh, ul = [], []                  # (goals, tactic) pair hashes and tactic+EOS lengths of trainable rows
    S = collections.Counter(); hist = np.zeros(24, dtype=np.float64); histu = np.zeros(24, dtype=np.int64)
    chars = collections.Counter(); coll = {}; dev = []
    rng = random.Random(J.stable_hash(os.path.basename(os.path.dirname(os.path.dirname(f))) + "/" + os.path.basename(f)))
    for g in range(pf.metadata.num_row_groups):
        t = pf.read_row_group(g, columns=cols).to_pydict()
        n_rg = len(t["tactic"])
        for i in range(n_rg):
            S["rows"] += 1
            tac = (t["tactic"][i] or "").strip(); goals = t["goals_before"][i]
            if not tac or not goals: S["empty"] += 1; continue
            if len(tac) > 192: S["tac_gt192"] += 1; continue      # ATOM 192 cap = model tactic window = search cap
            if (off + i) in ov or any(t[k][i] for k in fl): S["overlay_flag"] += 1; continue
            cl = t["problem_cluster_id"][i] if "problem_cluster_id" in t else None
            if cl is not None and cl in excl: S["holdout579"] += 1; continue
            dup = "is_duplicate_helper" in t and t["is_duplicate_helper"][i]
            devb = J.in_dev_bucket(cl)
            if dup: S["dup_helper"] += 1; continue
            s, st = J.project(goals)
            if devb:
                S["dev_bucket"] += 1
                if st != "drop": dev.append((s, tac, c))
                continue
            fam = t["family_id"][i] if "family_id" in t else None
            w = famw(fam)
            S["eligible"] += 1; S["w_eligible"] += w
            S[st] += 1; S["w_" + st] += w
            if st == "drop":
                continue
            sup = len(tac) + 1; proc = len(s) + 1 + sup
            uh.append(J.stable_hash("\x00".join(goals) + "\x01" + tac)); ul.append(sup)
            S["sup"] += sup; S["proc"] += proc; S["w_sup"] += w * sup; S["w_proc"] += w * proc
            b = min(23, proc // 64); hist[b] += w; histu[b] += 1
            if st == "proj":
                orig = "\n".join(goals)
                if "⋯\n" in s: S["proj_ctx_cut"] += 1
                if len(goals) > 1: S["proj_multi_goal"] += 1
                ids = [x for x in J.tactic_idents(tac) if x in orig]
                S["id_in_orig"] += len(ids); S["id_survive"] += sum(1 for x in ids if x in s)
                ph, oh = J.stable_hash(s), J.stable_hash(orig)
                if ph in coll and coll[ph] != oh: coll[ph] = -1
                else: coll.setdefault(ph, oh)
            if rng.random() < 0.025:
                chars.update(s); chars.update(tac)
        off += n_rg
    return c, S, hist, histu, chars, coll, dev, (np.array(uh, dtype=np.uint64), np.array(ul, dtype=np.int32))


def main():
    pool = Pool(nproc)
    # pass 0
    tasks = [(c, f) for c in ALL_LINEAGE for f in files_any(c)]
    cs = collections.defaultdict(set)
    for c, s in pool.imap_unordered(p0, tasks):
        cs[c] |= s
    other = set().union(*[v for k, v in cs.items() if k != "numina"])
    excl = sorted(cs["numina"] & other)
    json.dump({"rule": "numina clusters present in any other v0.6 configuration (incl. nemotron_cc_by_sa)",
               "n": len(excl), "clusters": excl}, open(os.path.join(aux, "excl_clusters.json"), "w"))
    print("HOLDOUT_CLUSTERS", len(excl), flush=True)
    excl = set(excl)
    # pass 1
    tasks = [(c, f, excl) for c in CFGS if c != "mathlib" for f in J.config_files(root, c)]
    fam = collections.defaultdict(collections.Counter); orig = {}; ex1 = collections.defaultdict(collections.Counter)
    for c, fc, o, ex in pool.imap_unordered(p1, tasks):
        fam[c].update(fc); ex1[c].update(ex)
        if c == "computational_certs": orig.update(o)
    for c, fc in fam.items():
        if c != "computational_certs":
            pickle.dump(dict(fc), open(os.path.join(aux, f"fam_{c}.pkl"), "wb"))
    certs = {k: (orig[k], n) for k, n in fam["computational_certs"].items()}
    pickle.dump(certs, open(os.path.join(aux, "certs_orig.pkl"), "wb"))
    print("FAMILIES", {c: len(v) for c, v in fam.items()}, flush=True)

    def wfun(c):
        if c == "mathlib": return lambda f: 1.0
        if c == "computational_certs": return lambda f: math.sqrt(certs[f][0]) / certs[f][1] if f in certs else 0.0
        d = fam[c]; return lambda f: 1.0 / math.sqrt(d[f]) if d.get(f) else 0.0
    # pass 2 (functions are rebuilt in workers from module-level data: pass dicts, not lambdas)
    global FAM, CERTS
    tasks = [(c, f, excl, None) for c in CFGS for f in J.config_files(root, c)]
    res = collections.defaultdict(lambda: {"S": collections.Counter(), "hist": np.zeros(24), "histu": np.zeros(24, dtype=np.int64),
                                           "coll": {}, "dev": []})
    chars = collections.Counter(); uniq = collections.defaultdict(list)
    FAM, CERTS = fam, certs
    pool.close(); pool = Pool(nproc, initializer=_init, initargs=(dict((c, dict(v)) for c, v in fam.items()), certs))
    for c, S, h, hu, ch, coll, dev, u in pool.imap_unordered(_p2w, tasks):
        uniq[c].append(u)
        r = res[c]; r["S"].update(S); r["hist"] += h; r["histu"] += hu; chars.update(ch); r["dev"].extend(dev)
        for k, v in coll.items():
            if k in r["coll"] and r["coll"][k] != v: r["coll"][k] = -1
            else: r["coll"].setdefault(k, v)
    pool.close()
    counts = {"unit": "tactic+EOS characters (len(stripped tactic)+1) of trainable rows: after empty/>192, overlay flags, "
                      "579-cluster guard, dev bucket, duplicate helpers and projection drops",
              "dedup_key": "exact (ordered goals_before list, stripped tactic)",
              "overlay": J.overlay_digest(OVL),
              "configs": {}}
    for c in CFGS:
        hs = np.concatenate([a for a, _ in uniq[c]]); ls = np.concatenate([b for _, b in uniq[c]])
        _, first = np.unique(hs, return_index=True)
        counts["configs"][c] = {"rows": int(len(hs)), "sup_chars": int(ls.sum(dtype=np.int64)),
                                "unique_pairs": int(len(first)), "unique_sup_chars": int(ls[first].sum(dtype=np.int64))}
    del uniq
    json.dump(counts, open(os.path.join(aux, "counts.json"), "w"), indent=1)
    print("COUNTS", json.dumps(counts["configs"]), flush=True)
    # vocabulary: characters seen >= 20 times in the 2.5% sample
    keep = sorted(ch for ch, n in chars.items() if n >= 20)
    vocab = {ch: i + 4 for i, ch in enumerate(keep)}
    json.dump(vocab, open(os.path.join(aux, "vocab.json"), "w"), ensure_ascii=False)
    unk_mass = sum(n for ch, n in chars.items() if ch not in vocab) / max(1, sum(chars.values()))
    # weights + audit
    wj = json.load(open(win))
    out = {"window": J.W_DEFAULT, "projection": J.TP_VERSION, "holdout_clusters": len(excl), "overlay_sha256sums": counts["overlay"], "vocab_size": len(vocab) + 4,
           "unk_char_mass": unk_mass, "configs": {}}
    mean_w = {}
    for c in CFGS:
        S = res[c]["S"]; n = res[c]["coll"]
        ncol = sum(1 for v in n.values() if v == -1)
        mean_w[c] = round(S["w_sup"] / max(1e-9, S["w_eligible"] - S["w_drop"]), 6)
        out["configs"][c] = {
            "rows": S["rows"], "empty": S["empty"], "tac_gt192": S["tac_gt192"], "overlay_flag_rows": S["overlay_flag"],
            "holdout579_rows": S["holdout579"],
            "dev_bucket_rows": S["dev_bucket"], "dup_helper_rows": S["dup_helper"], "eligible": S["eligible"],
            "share_fit": S["fit"] / max(1, S["eligible"]), "share_proj": S["proj"] / max(1, S["eligible"]),
            "share_drop": S["drop"] / max(1, S["eligible"]),
            "w_share_proj": S["w_proj"] / max(1e-9, S["w_eligible"]), "w_share_drop": S["w_drop"] / max(1e-9, S["w_eligible"]),
            "proj_ctx_cut_share_of_proj": S["proj_ctx_cut"] / max(1, S["proj"]),
            "proj_multi_goal_share_of_proj": S["proj_multi_goal"] / max(1, S["proj"]),
            "distinct_projected_states": len(n), "colliding_projected_states": ncol,
            "collision_rate_projected_states": ncol / max(1, len(n)),
            "tactic_ident_survival": S["id_survive"] / max(1, S["id_in_orig"]), "tactic_idents_in_orig": S["id_in_orig"],
            "sup_chars": S["sup"], "proc_chars": S["proc"], "k_unweighted": S["proc"] / max(1, S["sup"]),
            "k_weighted": S["w_proc"] / max(1e-9, S["w_sup"]), "mean_sup_chars_weighted": mean_w[c],
            "families": len(fam.get(c, {})) if c != "mathlib" else None,
            "len_hist64_weighted": list(np.round(res[c]["hist"] / max(1e-9, res[c]["hist"].sum()), 5)),
        }
    sh = wj["shares"]; tot = sum(sh.values())
    out["k_mix"] = sum(sh[c] / tot * out["configs"][c]["k_weighted"] for c in CFGS if sh.get(c))
    wj["mean_sup_chars_weighted"] = mean_w
    wj["data_fingerprint"] = J.data_fingerprint(root, CFGS); wj["fingerprint_configs"] = CFGS
    out["data_fingerprint"] = wj["data_fingerprint"]
    json.dump(wj, open(os.path.join(aux, "weights.json"), "w"), indent=1)
    # dev set: 2,000 holdout-bucket rows drawn by the mix shares, + 1,000 Mathlib validation rows outside dev-panel files
    rng = random.Random(20270101)
    pool_dev = collections.defaultdict(list)
    for c in CFGS:
        for s, t, cc in res[c]["dev"]: pool_dev[c].append((s, t))
    dev = []
    for c in CFGS:
        k = int(round(2000 * sh.get(c, 0) / tot)); L = sorted(pool_dev[c]); rng.shuffle(L); dev += [(s, t, c) for s, t in L[:k]]
    panel_files = {json.loads(l)["file"] for l in open(devtargets)}
    v = pq.read_table(os.path.join(root, "data", "mathlib", "freeze-01", "validation.parquet"), columns=["file", "tactic", "goals_before"]).to_pydict()
    cand = [i for i in range(len(v["file"])) if v["file"][i] not in panel_files and 0 < len((v["tactic"][i] or "").strip()) <= 192 and v["goals_before"][i]]
    rng.shuffle(cand)
    for i in cand[:1000]:
        s, st = J.project(v["goals_before"][i])
        if st != "drop": dev.append((s, v["tactic"][i].strip(), "mathlib_validation_nonpanel"))
    with open(os.path.join(aux, "dev.jsonl"), "w") as f:
        for s, t, c in dev: f.write(json.dumps({"goal": s, "tactic": t, "src": c}, ensure_ascii=False) + "\n")
    out["dev_rows"] = collections.Counter(c for _, _, c in dev)
    json.dump(out, open(os.path.join(aux, "audit.json"), "w"), indent=1)
    print("AUDIT", json.dumps({k: v for k, v in out.items() if k != "configs"}), flush=True)
    for c in CFGS:
        print("CFG", c, json.dumps({k: v for k, v in out["configs"][c].items() if k != "len_hist64_weighted"}), flush=True)


def _init(fam, certs):
    global FAM, CERTS
    FAM, CERTS = fam, certs


def _p2w(args):
    c, f, excl, _ = args
    if c == "mathlib": w = lambda x: 1.0
    elif c == "computational_certs": w = lambda x: math.sqrt(CERTS[x][0]) / CERTS[x][1] if x in CERTS else 0.0
    else:
        d = FAM[c]; w = lambda x: 1.0 / math.sqrt(d[x]) if d.get(x) else 0.0
    return p2((c, f, excl, w))


if __name__ == "__main__":
    main()
