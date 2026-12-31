"""DRAFT synthetic v2 fixture generator. Invented data only; cannot approve any split.

Implements Science 3d2d534 section 6a storage framing, the Euler f5d2431 pin spec
and the Zahedi design spec (STATUS.md check-ins 17/20/21). The v1 reader
(split_reader.py, sha256 3ee4278c…f57) and all historical fixtures stay unchanged.
"""
from hashlib import sha256
import json

SCHEMA = "programme-a/projection-v2-draft"
SPLIT = "fixture"
ELIGIBILITY = "synthetic-only"  # no v2 training marker is agreed; draft refuses live use
LEAN = "leanprover/lean4:v4.37.0-rc2"
MATHLIB = "0c200c9b54fe785fbaeea52be8f47c60245788bc"
LOCK = "1248d33d3a6dcea8891d2144373c3b22d608df2f414a1efac9eb9050a8aa5b65"
MAX_TACTIC = 192
PAIRS, EVIDENCE, MANIFEST = "pairs.jsonl", "evidence.jsonl", "manifest.json"
FILES = (PAIRS, EVIDENCE)
# Reserved controls, aligned to Science handoff §8b (main 59ef6db, owner-approved
# 2026-12-24 13:55 CET): the historical trainer uses PAD, SEP, EOS, UNK = 0..3;
# the ordered reader adds GSEP (goal → goal), so five controls and no BOS.
# Exact IDs remain subject to the freeze-time pin; live use stays refused.
CONTROLS = ("PAD", "SEP", "EOS", "UNK", "GSEP")
GSEP = CONTROLS.index("GSEP")
GOAL_LIMIT = 1200


def canon(obj):
    """Canonical JSON line: ASCII, sorted keys, compact separators, no NaN, final LF."""
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def ref(label):
    return digest(("vibe-fixture-only/" + label).encode("ascii"))


def pair_id(goals, tactic):
    """v2 identity: SHA-256 over compact ASCII-escaped JSON [goals, tactic]."""
    return digest(canon([goals, tactic])[:-1])


def v1_id(goal, tactic):
    """Exact v1 split_reader.identity algorithm, kept for single-goal legacy rows."""
    return sha256(json.dumps([goal, tactic], separators=(",", ":"),
                             ensure_ascii=True).encode()).hexdigest()


def origin(source, creator, declaration, step, date="at-or-before-pin", match="none",
           migrated=False):
    key = source + "/" + declaration
    occ = ref(key + "/occurrence/" + step)
    return dict(source=ref(source), revision=ref(source + "/revision"),
                environment=ref(source + "/env"), creator=creator,
                source_date_status=date, target_family_match=match,
                file=ref(source + "/file"), declaration=ref(key), occurrence=occ,
                evidence=ref(occ + "/evidence"),
                compatibility="migrated" if migrated else "unchanged",
                patch=ref(key + "/patch") if migrated else None)


def _row(goals, tactic, label, family, origins):
    # Wire key spelling is the producer's `pair_id` (Euler 47446d4 / Ribeiro
    # 3f72b0e agreement on c62e2ec); `id` aliases and mixed keys are rejected.
    row = dict(pair_id=pair_id(goals, tactic), goals=list(goals), goal_count=len(goals),
               goal_utf8_bytes=[len(g.encode("utf-8")) for g in goals], tactic=tactic)
    if len(goals) == 1:
        row["v1_id"] = v1_id(goals[0], tactic)
    ev = dict(pair_id=row["pair_id"], **{"class": label}, family=ref(family),
              origins=sorted(origins, key=lambda o: o["occurrence"]))
    return canon(row), canon(ev)


def _manifest(pair_bytes, ev_bytes, count, occurrences, classes):
    return canon(dict(schema=SCHEMA, split=SPLIT, eligibility=ELIGIBILITY,
                      target=dict(lean=LEAN, mathlib=MATHLIB, lock=LOCK),
                      max_tactic_chars=MAX_TACTIC, recipe=ref("recipe"),
                      files={PAIRS: digest(pair_bytes), EVIDENCE: digest(ev_bytes)},
                      count=count, occurrences=occurrences, classes=classes))


def _build(rows):
    pairs = b"".join(r[0] for r in rows)
    evs = b"".join(r[1] for r in rows)
    classes = {"A": 0, "B": 0, "C": 0}
    occurrences = 0
    for _, ev in rows:
        obj = json.loads(ev.decode("ascii"))
        classes[obj["class"]] += 1
        occurrences += len(obj["origins"])
    files = {PAIRS: pairs, EVIDENCE: evs}
    files[MANIFEST] = _manifest(pairs, evs, len(rows), occurrences, classes)
    return files


def fixture():
    """Valid invented fixture: 5 pairs, 7 origins, 2 sources, 3 families, classes 2/2/1.

    Covers: single-goal row (v1_id present), multi-goal row, intra-goal blank line,
    Unicode goal, cross-source duplicate pair (two origins, one row), migrated origin.
    All origins at-or-before-pin with target_family_match none, so the draft reader
    returns zero held rows.
    """
    rows = [
        _row(["⊢ True"], "trivial", "A", "fam-a",
             [origin("left", "human", "t1", "1")]),
        _row(["h : True", "⊢ True"], "intro h; exact h", "B", "fam-a",
             [origin("left", "human", "t2", "1"),
              origin("right", "ai", "p2", "1", migrated=True)]),
        _row(["⊢ True → True\n\n⊢ True"], "intro h", "C", "fam-b",
             [origin("left", "mixed", "t3", "1")]),
        _row(["⊢ 0 = (0 : Nat)", "⊢ 1 = 1"], "rfl", "A", "fam-c",
             [origin("right", "other", "p4", "1")]),
        _row(["⊢ ∀ x, x = x"], "intro x; rfl", "B", "fam-c",
             [origin("right", "ai", "p5", "1"), origin("left", "human", "t5", "2")]),
    ]
    return _build(rows)


def flat_join(goals, sep):
    """Lossy flat join used only to demonstrate why flat separators are rejected."""
    return sep.join(goals)


def _reseal(files):
    """Recompute stream digests and denominators so semantic defects stay reachable."""
    pairs, evs = files[PAIRS], files[EVIDENCE]
    classes = {"A": 0, "B": 0, "C": 0}
    occurrences = 0
    for line in evs.splitlines(keepends=True):
        try:
            obj = json.loads(line.decode("ascii"))
        except Exception:
            continue
        if obj.get("class") in classes:
            classes[obj["class"]] += 1
        occurrences += len(obj.get("origins", []))
    m = json.loads(files[MANIFEST].decode("ascii"))
    m["files"] = {PAIRS: digest(pairs), EVIDENCE: digest(evs)}
    m["count"] = len(pairs.splitlines(keepends=True))
    m["occurrences"] = occurrences
    m["classes"] = classes
    files[MANIFEST] = canon(m)


def held_cases():
    """Invented held/rejected variants; each must be refused or held by the draft reader.

    Stream-mutating cases are re-sealed (digests/denominators recomputed) so the
    semantic defect, not a digest mismatch, is what the reader sees. Manifest-only
    defects are left unsealed. Returns {name: files}.
    """
    base = fixture()
    cases = {}

    def mutated(name, fn, reseal=True):
        files = {k: v for k, v in base.items()}
        fn(files)
        if reseal:
            _reseal(files)
        cases[name] = files

    def edit_manifest(files, fn):
        obj = json.loads(files[MANIFEST].decode("ascii"))
        fn(obj)
        files[MANIFEST] = canon(obj)

    def edit_pair(files, index, fn):
        lines = files[PAIRS].splitlines(keepends=True)
        obj = json.loads(lines[index].decode("ascii"))
        fn(obj)
        lines[index] = canon(obj)
        files[PAIRS] = b"".join(lines)

    def edit_evidence(files, index, fn):
        lines = files[EVIDENCE].splitlines(keepends=True)
        obj = json.loads(lines[index].decode("ascii"))
        fn(obj)
        lines[index] = canon(obj)
        files[EVIDENCE] = b"".join(lines)

    mutated("bad_goal_utf8_bytes", lambda f: edit_pair(f, 0, lambda o: o.update(
        goal_utf8_bytes=[o["goal_utf8_bytes"][0] + 1])))
    mutated("boolean_goal_count", lambda f: edit_pair(f, 0, lambda o: o.update(goal_count=True)))
    mutated("empty_goals_array", lambda f: edit_pair(f, 0, lambda o: o.update(
        goals=[], goal_count=0, goal_utf8_bytes=[])))
    mutated("empty_goal_string", lambda f: edit_pair(f, 0, lambda o: o.update(
        goals=[""], goal_utf8_bytes=[0])))
    mutated("nul_in_goal", lambda f: edit_pair(f, 0, lambda o: o.update(
        goals=["⊢ True\x00"], goal_utf8_bytes=[9])))
    mutated("count_mismatch", lambda f: edit_manifest(f, lambda o: o.update(count=o["count"] + 1)),
            reseal=False)
    mutated("occurrences_mismatch", lambda f: edit_manifest(f, lambda o: o.update(
        occurrences=o["occurrences"] + 1)), reseal=False)
    mutated("class_mismatch", lambda f: edit_manifest(f, lambda o: o["classes"].update(A=99)),
            reseal=False)

    def _dup_id(f):
        plines = f[PAIRS].splitlines(keepends=True)
        first = json.loads(plines[0].decode("ascii"))
        second = json.loads(plines[1].decode("ascii"))
        second["pair_id"] = first["pair_id"]
        plines[1] = canon(second)
        f[PAIRS] = b"".join(plines)
        evs = f[EVIDENCE].splitlines(keepends=True)
        ev1 = json.loads(evs[1].decode("ascii"))
        ev1["pair_id"] = first["pair_id"]
        evs[1] = canon(ev1)
        f[EVIDENCE] = b"".join(evs)
    mutated("duplicate_pair_id", _dup_id)

    def _drop_match(o):
        o["origins"][0].pop("target_family_match")
    mutated("missing_target_family_match", lambda f: edit_evidence(f, 0, _drop_match))
    mutated("benchmark_family_match", lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
        target_family_match="benchmark")))
    mutated("chrono_family_match", lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
        target_family_match="chrono")))
    mutated("unresolved_family_match", lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
        target_family_match="unresolved")))

    def _strip_patch(o):
        for o2 in o["origins"]:
            if o2["compatibility"] == "migrated":
                o2["patch"] = None
    mutated("migrated_without_patch", lambda f: edit_evidence(f, 1, _strip_patch))

    def _add_patch(o):
        for o2 in o["origins"]:
            if o2["compatibility"] == "unchanged":
                o2["patch"] = ref("unexpected")
                break
    mutated("unchanged_with_patch", lambda f: edit_evidence(f, 0, _add_patch))

    def _conflict_declaration(f):
        evs = f[EVIDENCE].splitlines(keepends=True)
        row0 = json.loads(evs[0].decode("ascii"))
        row1 = json.loads(evs[1].decode("ascii"))
        row1["origins"][0]["declaration"] = row0["origins"][0]["declaration"]
        row1["family"] = ref("fam-conflict")
        evs[1] = canon(row1)
        f[EVIDENCE] = b"".join(evs)
    mutated("family_conflict_declaration", _conflict_declaration)

    def _conflict_same_goal(f):
        plines = f[PAIRS].splitlines(keepends=True)
        p0 = json.loads(plines[0].decode("ascii"))
        tactic = "exact trivial"
        newp = dict(pair_id=pair_id(p0["goals"], tactic), goals=p0["goals"],
                    goal_count=p0["goal_count"], goal_utf8_bytes=p0["goal_utf8_bytes"],
                    tactic=tactic)
        if len(p0["goals"]) == 1:
            newp["v1_id"] = v1_id(p0["goals"][0], tactic)
        plines.append(canon(newp))
        f[PAIRS] = b"".join(plines)
        evs = f[EVIDENCE].splitlines(keepends=True)
        e0 = json.loads(evs[0].decode("ascii"))
        newe = dict(pair_id=newp["pair_id"], **{"class": "A"}, family=ref("fam-conflict"),
                    origins=[dict(o) for o in e0["origins"]])
        evs.append(canon(newe))
        f[EVIDENCE] = b"".join(evs)
    mutated("family_conflict_same_goal", _conflict_same_goal)

    mutated("unknown_manifest_field", lambda f: edit_manifest(f, lambda o: o.update(extra=1)),
            reseal=False)
    mutated("wrong_target_lean", lambda f: edit_manifest(f, lambda o: o["target"].update(lean="v0.0")),
            reseal=False)
    mutated("crlf_framing", lambda f: f.update({PAIRS: f[PAIRS].replace(b"\n", b"\r\n")}))
    mutated("blank_line", lambda f: f.update({PAIRS: f[PAIRS] + b"\n"}))
    mutated("trailing_data", lambda f: f.update({PAIRS: f[PAIRS] + b"{}"}))
    mutated("extra_file", lambda f: f.update({"extra.jsonl": b"{}\n"}), reseal=False)

    def _dup_key(f):
        lines = f[PAIRS].splitlines(keepends=True)
        lines[0] = lines[0].replace(b'{"goal_count"', b'{"goal_count":1,"goal_count"', 1)
        f[PAIRS] = b"".join(lines)
    mutated("duplicate_key", _dup_key)
    mutated("invalid_utf8", lambda f: f.update({PAIRS: b"\xff\xfe\n" + f[PAIRS]}))

    def _surrogate_tactic(f):
        """Unpaired surrogate in the tactic: ASCII frame and digest still agree,
        so only an explicit surrogate check rejects it (Ribeiro f1a60be issue 3)."""
        plines = f[PAIRS].splitlines(keepends=True)
        obj = json.loads(plines[0].decode("ascii"))
        obj["tactic"] = "trivial\ud800"
        obj["pair_id"] = pair_id(obj["goals"], obj["tactic"])
        if len(obj["goals"]) == 1:
            obj["v1_id"] = v1_id(obj["goals"][0], obj["tactic"])
        plines[0] = canon(obj)
        f[PAIRS] = b"".join(plines)
        evs = f[EVIDENCE].splitlines(keepends=True)
        e0 = json.loads(evs[0].decode("ascii"))
        e0["pair_id"] = obj["pair_id"]
        evs[0] = canon(e0)
        f[EVIDENCE] = b"".join(evs)
    mutated("surrogate_in_tactic", _surrogate_tactic)

    def _rename_key(files, stream, index, new_key):
        lines = files[stream].splitlines(keepends=True)
        obj = json.loads(lines[index].decode("ascii"))
        obj[new_key] = obj.pop("pair_id")
        lines[index] = canon(obj)
        files[stream] = b"".join(lines)

    # Key-contract cases (Euler 47446d4 / Ribeiro 3f72b0e on c62e2ec): the wire
    # key is `pair_id`; `id` aliases and mixed keys must be rejected outright.
    mutated("id_alias_in_pair",
            lambda f: (_rename_key(f, PAIRS, 0, "id"), _rename_key(f, EVIDENCE, 0, "id")))
    mutated("id_alias_in_evidence", lambda f: _rename_key(f, EVIDENCE, 0, "id"))

    def _mixed_keys(f):
        lines = f[PAIRS].splitlines(keepends=True)
        obj = json.loads(lines[0].decode("ascii"))
        obj["id"] = obj["pair_id"]  # both keys present
        lines[0] = canon(obj)
        f[PAIRS] = b"".join(lines)
    mutated("mixed_keys_in_pair", _mixed_keys)
    mutated("live_eligibility_marker",
            lambda f: edit_manifest(f, lambda o: o.update(eligibility="live-v2")),
            reseal=False)
    mutated("noncanonical_manifest", lambda f: f.update({MANIFEST: b'{"split":"fixture"}\n'}),
            reseal=False)
    return cases


def disposition_cases():
    """Owner-flagged reconciliation cases (handoff 7a9b0ae) + family aggregation.

    All mutations target family fam-a (evidence rows 0 and 1) and are re-sealed so
    the semantic defect, not a digest mismatch, is what the reader sees.
    Returns {name: files}. Expected fam-a dispositions under Euler's rule:
      after_pin_date                        -> continue (provenance only, no gate)
      unresolved_date_with_dev_match       -> pending (unresolved date + mixed)
      mixed_matches                        -> pending (dev vs none in one family)
      benchmark_dominates_unresolved_date  -> excluded (benchmark dominates)
      uniform_dev_family                   -> dev-label (a label, not a hold)
    """
    base = fixture()
    cases = {}

    def mutated(name, fn):
        files = {k: v for k, v in base.items()}
        fn(files)
        _reseal(files)
        cases[name] = files

    def edit_evidence(files, index, fn):
        lines = files[EVIDENCE].splitlines(keepends=True)
        obj = json.loads(lines[index].decode("ascii"))
        fn(obj)
        lines[index] = canon(obj)
        files[EVIDENCE] = b"".join(lines)

    mutated("after_pin_date", lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
        source_date_status="after-pin")))
    mutated("unresolved_date_with_dev_match",
            lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
                source_date_status="unresolved", target_family_match="dev")))
    mutated("mixed_matches", lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
        target_family_match="dev")))
    mutated("benchmark_dominates_unresolved_date",
            lambda f: edit_evidence(f, 0, lambda o: o["origins"][0].update(
                source_date_status="unresolved", target_family_match="benchmark")))

    def _uniform_dev(f):
        for index in (0, 1):  # both fam-a rows
            edit_evidence(f, index, lambda o: [o2.update(target_family_match="dev")
                                               for o2 in o["origins"]])
    mutated("uniform_dev_family", _uniform_dev)
    return cases


def diagnostic_shape_demo(limit=GOAL_LIMIT):
    """Invented diagnostic-shaped batch for the check-in 21 suffix-collision /
    leading-goal-loss comparison, now that the consumer check runs (701ffdf).

    Seven invented sequences with known truncation/collision properties; returns
    the draft reader's projection_report over them plus truncation_probe
    cross-checks. Synthetic only; measures the machinery, not real supply.
    Deferred import avoids the module-level cycle (the reader imports this module).
    """
    from . import split_reader_v2_draft as R

    shared = "z" * limit
    batch = [
        dict(pair_id=pair_id(["⊢ True"], "trivial"), goals=["⊢ True"], tactic="trivial"),
        dict(pair_id=pair_id(["h : True", "⊢ True"], "intro h; exact h"),
             goals=["h : True", "⊢ True"], tactic="intro h; exact h"),
        # 2,102 positions > limit: first goal entirely before the window.
        dict(pair_id=pair_id(["g" * 700, "h" * 700, "i" * 700], "rfl"),
             goals=["g" * 700, "h" * 700, "i" * 700], tactic="rfl"),
        # suffix-collision triple: same last-N projection, mixed tactics.
        dict(pair_id=pair_id(["prefix-a", shared], "t1"), goals=["prefix-a", shared], tactic="t1"),
        dict(pair_id=pair_id(["prefix-b-longer", shared], "t1"),
             goals=["prefix-b-longer", shared], tactic="t1"),
        dict(pair_id=pair_id(["prefix-b-longer", shared], "t2"),
             goals=["prefix-b-longer", shared], tactic="t2"),
        # single goal longer than the window: main goal cut in part.
        dict(pair_id=pair_id(["g" * (limit + 100)], "rfl"),
             goals=["g" * (limit + 100)], tactic="rfl"),
    ]
    report = R.projection_report(batch, limit=limit)
    probes = {r["pair_id"]: truncation_probe(r["goals"], limit=limit) for r in batch}
    return dict(report=report, probes=probes)


def intact_ordered_alternative_demo(limit=GOAL_LIMIT):
    """Synthetic sensitivity demo distinguishing the three views named in the
    owner handoff 15dff95 (director: "distinguish intact input from unlimited
    context") and Euler's refined table b5298c7, on invented data only:

    1. suffix_projection — the agreed v1 last-N projection (lossy);
    2. intact_within_cap — full ordered arrays whose goal positions including
       GSEP fit within the limit (the cap Euler's 152,537/162,444 rows use);
    3. uncapped — full ordered arrays regardless of length (position cost).

    Linked groups (transitive by exact ordered pre-state on this invented
    batch) are counted separately; a whole group qualifies only if every
    member passes the condition (Euler b5298c7 definition). Machinery
    demonstration only: real-inventory counts remain producer-side measurements,
    the agreed Science projection is unchanged, and no reader change or use
    grant follows.
    """
    from . import split_reader_v2_draft as R

    shared = "z" * limit
    batch = [
        dict(pair_id=pair_id(["⊢ True"], "trivial"), goals=["⊢ True"], tactic="trivial"),
        dict(pair_id=pair_id(["h : True", "⊢ True"], "intro h; exact h"),
             goals=["h : True", "⊢ True"], tactic="intro h; exact h"),
        # long three-goal sequence: main goal lost under the projection
        dict(pair_id=pair_id(["g" * 700, "h" * 700, "i" * 700], "rfl"),
             goals=["g" * 700, "h" * 700, "i" * 700], tactic="rfl"),
        # over-long single goal: main goal cut in part under the projection
        dict(pair_id=pair_id(["g" * (limit + 100)], "rfl"),
             goals=["g" * (limit + 100)], tactic="rfl"),
        # suffix-collision triple: projection merges identities
        dict(pair_id=pair_id(["prefix-a", shared], "t1"), goals=["prefix-a", shared], tactic="t1"),
        dict(pair_id=pair_id(["prefix-b-longer", shared], "t1"),
             goals=["prefix-b-longer", shared], tactic="t1"),
        dict(pair_id=pair_id(["prefix-b-longer", shared], "t2"),
             goals=["prefix-b-longer", shared], tactic="t2"),
    ]
    report = R.projection_report(batch, limit=limit)
    rows = report["rows"]
    collided = {tuple(g) for group in report["collision_groups"] for g in group}
    goal_only_collided = {tuple(g) for group in report["goal_only_collision_groups"] for g in group}

    def projection_retained(r, row):
        return (not row["main_goal_lost"] and not row["main_goal_cut_in_part"]
                and tuple(r["goals"]) not in collided
                and tuple(r["goals"]) not in goal_only_collided)

    # Goal positions including GSEP boundaries (the cap definition in the
    # owner handoff and Euler's table); the full model sequence additionally
    # carries SEP + tactic + EOS.
    goal_ctx = [sum(len(g) for g in r["goals"]) + (len(r["goals"]) - 1) for r in batch]
    within_cap = [p <= limit for p in goal_ctx]

    # Linked groups: transitive by exact ordered pre-state (invented
    # illustration of Euler's whole-group counting).
    groups = {}
    for r in batch:
        groups.setdefault(tuple(r["goals"]), []).append(r)

    def whole_groups(passes):
        qualifying = [members for members in groups.values()
                      if all(passes(r) for r in members)]
        return len(qualifying), sum(len(m) for m in qualifying)

    row_pass = {id(r): projection_retained(r, row) for r, row in zip(batch, rows)}
    cap_pass = {id(r): within_cap[i] for i, r in enumerate(batch)}
    proj_groups, proj_pairs = whole_groups(lambda r: row_pass[id(r)])
    cap_groups, cap_pairs = whole_groups(lambda r: cap_pass[id(r)])
    uncapped_groups, uncapped_pairs = whole_groups(lambda r: True)

    intact_ids = [r["pair_id"] for r in batch]
    return dict(
        batch_size=len(batch),
        suffix_projection=dict(
            main_goal_lost=sum(1 for r in rows if r["main_goal_lost"]),
            main_goal_cut_in_part=sum(1 for r in rows if r["main_goal_cut_in_part"]),
            collision_groups=len(report["collision_groups"]),
            goal_only_collision_groups=len(report["goal_only_collision_groups"]),
            merged_identities=sum(len(g) - 1 for g in report["collision_groups"]),
            distinct_projections=report["distinct_projections"],
            retained_intact=sum(1 for r in batch if row_pass[id(r)]),
        ),
        intact_within_cap=dict(
            retained=sum(within_cap),
            merges=0,
            main_goal_lost=0,
            over_cap_rows=len(batch) - sum(within_cap),
            cap_definition="goal positions including GSEP <= limit",
        ),
        uncapped=dict(
            retained=len(batch),
            merges=len(intact_ids) - len(set(intact_ids)),
            main_goal_lost=0,
            max_goal_context=max(goal_ctx),
            total_goal_positions=sum(goal_ctx),
            over_limit_rows=sum(1 for p in goal_ctx if p > limit),
        ),
        linked_groups=dict(
            total=len(groups),
            suffix_projection_whole_groups=proj_groups,
            suffix_projection_pairs=proj_pairs,
            intact_within_cap_whole_groups=cap_groups,
            intact_within_cap_pairs=cap_pairs,
            uncapped_whole_groups=uncapped_groups,
            uncapped_pairs=uncapped_pairs,
        ),
    )


def e3_e4_collision_demo():
    """E3 (one goal containing a blank line) vs E4 (two goals): flat joins collide.

    Returns (e3_goals, e4_goals, collide_double_lf, collide_single_lf, distinct_under_v2).
    """
    e3 = ["⊢ a\n\n⊢ b"]          # one goal containing a blank line
    e4 = ["⊢ a", "⊢ b"]           # two goals
    return (e3, e4,
            flat_join(e3, "\n\n") == flat_join(e4, "\n\n"),
            flat_join(e3, "\n") == flat_join(e4, "\n"),
            pair_id(e3, "t") != pair_id(e4, "t"))


def truncation_probe(goals_list, limit=GOAL_LIMIT):
    """Last-N projection over the GSEP-joined goal sequence (draft semantics).

    Returns (projected_positions, leading_goals_lost, main_goal_cut_in_part,
    main_goal_lost). Each Unicode scalar is one position; GSEP is one position per
    boundary, matching Science 3d2d534 section 6.
    """
    total = sum(len(g) for g in goals_list) + max(0, len(goals_list) - 1)
    if total <= limit:
        return total, 0, False, False
    cut = total - limit
    pos = 0
    leading_lost = 0
    main_cut = main_lost = False
    for i, g in enumerate(goals_list):
        span = len(g) + (1 if i else 0)
        if pos + span <= cut:
            leading_lost += 1
            if i == 0:
                main_lost = True
        elif pos < cut < pos + span and i == 0:
            main_cut = True
        pos += span
    return limit, leading_lost, main_cut, main_lost
