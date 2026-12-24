"""DRAFT versioned v2 reader. Synthetic fixture mode only; NOT for live splits.

Implements the validation side of Science 3d2d534 section 6a, the Euler f5d2431 pin
spec, the accepted two-field chronology rule (STATUS.md check-ins 10/16) and the
Zahedi design spec (check-ins 17/20/21), including GSEP model encoding and
truncation-collision / leading-goal-loss reporting. The v1 reader is untouched.
Live use is refused: no v2 training eligibility marker is agreed.
"""
from hashlib import sha256
import json

from . import v2_fixture as F

# Wire key spelling is the producer's `pair_id` in BOTH pairs and evidence
# (Euler 47446d4 and Ribeiro 3f72b0e agreement on c62e2ec). `id` aliases and
# mixed keys are hard rejections; v1 is preserved untouched. Ribeiro additionally
# proposed a one-way pair_id->id mapping at the reader boundary; the divergent
# boundary-naming question is flagged in STATUS.md for tri-party convergence —
# this draft implements the stricter common reading (pair_id end to end).
PAIR_FIELDS = {"pair_id", "goals", "goal_count", "goal_utf8_bytes", "tactic"}
EVIDENCE_FIELDS = {"pair_id", "class", "family", "origins"}
ORIGIN_FIELDS = {"source", "revision", "environment", "creator", "source_date_status",
                 "target_family_match", "file", "declaration", "occurrence", "evidence",
                 "compatibility", "patch"}
MANIFEST_FIELDS = {"schema", "split", "eligibility", "target", "max_tactic_chars",
                   "recipe", "files", "count", "occurrences", "classes"}
TARGET_FIELDS = {"lean", "mathlib", "lock"}
HEX = set("0123456789abcdef")
CLASSES = ("A", "B", "C")
CREATORS = ("human", "ai", "mixed", "other")
DATE_STATUS = ("at-or-before-pin", "after-pin", "unresolved")
FAMILY_MATCH = ("none", "dev", "chrono", "benchmark", "unresolved")
COMPAT = ("unchanged", "migrated")


def need(ok, stage):
    if not ok:
        raise ValueError("v2 draft reader mismatch: " + stage)


def is_hex(s):
    return isinstance(s, str) and len(s) == 64 and set(s) <= HEX


def _no_dupes(pairs):
    keys = [k for k, _ in pairs]
    need(len(keys) == len(set(keys)), "duplicate key")
    return dict(pairs)


def _reject_constant(x):
    raise ValueError("v2 draft reader mismatch: non-finite number " + x)


def parse_line(raw):
    """One canonical JSON line or a mismatch. Enforces framing and canonical form."""
    need(isinstance(raw, bytes) and raw.endswith(b"\n") and not raw.endswith(b"\r\n"),
         "framing")
    body = raw[:-1]
    need(body and not body.endswith(b"\n"), "blank line")
    try:
        text = body.decode("ascii")
    except UnicodeDecodeError:
        raise ValueError("v2 draft reader mismatch: invalid UTF-8/ASCII")
    need("\x00" not in text, "NUL byte")
    obj = json.loads(text, object_pairs_hook=_no_dupes, parse_constant=_reject_constant)
    need(isinstance(obj, dict), "object")
    need(F.canon(obj) == raw, "non-canonical serialization")
    return obj


def parse_stream(raw, name):
    need(isinstance(raw, bytes) and raw, name + " empty")
    lines = raw.splitlines(keepends=True)
    need(b"".join(lines) == raw, name + " trailing data")
    return [parse_line(line) for line in lines]


def _check_target(target):
    need(isinstance(target, dict) and set(target) == TARGET_FIELDS, "target fields")
    need(target["lean"] == F.LEAN and target["mathlib"] == F.MATHLIB
         and target["lock"] == F.LOCK, "target constants")


def _has_surrogate(text):
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def _check_pair(row):
    need("id" not in row, "id alias rejected; the v2 wire key is pair_id")
    need(set(row) <= PAIR_FIELDS | {"v1_id"} and PAIR_FIELDS <= set(row), "pair fields")
    goals = row["goals"]
    need(isinstance(goals, list) and goals, "empty goals array")
    need(all(isinstance(g, str) and g and "\x00" not in g for g in goals), "goal strings")
    # Unpaired surrogates are rejected even when the ASCII JSON frame and the
    # digest agree (Ribeiro f1a60be static review, issue 3).
    need(all(not _has_surrogate(g) for g in goals), "goal surrogates")
    count = row["goal_count"]
    need(type(count) is int and count == len(goals), "goal_count (booleans rejected)")
    widths = row["goal_utf8_bytes"]
    need(isinstance(widths, list) and len(widths) == count, "goal_utf8_bytes length")
    need(all(type(w) is int and w == len(g.encode("utf-8")) for g, w in zip(goals, widths)),
         "goal_utf8_bytes values")
    tactic = row["tactic"]
    need(isinstance(tactic, str) and tactic and tactic == tactic.strip()
         and len(tactic) <= F.MAX_TACTIC and "\x00" not in tactic, "tactic surface")
    need(not _has_surrogate(tactic), "tactic surrogates")
    need(row["pair_id"] == F.pair_id(goals, tactic), "pair identity")
    if len(goals) == 1:
        need(row.get("v1_id") == F.v1_id(goals[0], tactic), "v1_id single-goal")
    else:
        need("v1_id" not in row, "v1_id only for single goals")
    return goals, tactic


def _check_origin(o):
    need(isinstance(o, dict) and set(o) == ORIGIN_FIELDS, "origin fields")
    for k in ("source", "revision", "environment", "file", "declaration", "occurrence",
              "evidence"):
        need(is_hex(o[k]), "origin reference " + k)
    need(o["creator"] in CREATORS, "creator")
    need(o["source_date_status"] in DATE_STATUS, "source_date_status")
    need(o["target_family_match"] in FAMILY_MATCH, "target_family_match")
    need(o["compatibility"] in COMPAT, "compatibility")
    if o["compatibility"] == "migrated":
        need(is_hex(o["patch"]), "migrated origin requires patch digest")
    else:
        need(o["patch"] is None, "unchanged origin must have null patch")
    return o


def family_disposition(origins):
    """Euler family_disposition semantics over ALL origins of one closed family.

    (proto-lean-corpus 1787b5e formalmath_chronology.py; owner handoff 7a9b0ae)
    - "benchmark" anywhere in the family -> "excluded" (dominates everything);
    - any unresolved date, any "chrono"/"unresolved" match, or mixed matches
      (more than one distinct match value) -> "pending";
    - uniform "dev" -> "dev-label" (a development label, NOT a hold);
    - uniform "none" -> "continue". An after-pin date never gates: it is
      provenance only, counted separately with zero extra conservative loss.
    Callers must supply complete families (blind coverage over the reader copy).
    """
    matches = [o["target_family_match"] for o in origins]
    dates = [o["source_date_status"] for o in origins]
    if "benchmark" in matches:
        return "excluded"
    distinct = set(matches)
    if "unresolved" in dates or distinct & {"chrono", "unresolved"} or len(distinct) != 1:
        return "pending"
    if distinct == {"dev"}:
        return "dev-label"
    return "continue"


def _pending_reasons(origins):
    """Why a family is pending (reported separately; disposition stays "pending")."""
    reasons = []
    dates = [o["source_date_status"] for o in origins]
    matches = {o["target_family_match"] for o in origins}
    if "unresolved" in dates:
        reasons.append("unresolved-date")
    if "chrono" in matches:
        reasons.append("chrono-match")
    if "unresolved" in matches:
        reasons.append("unresolved-match")
    if len(matches) > 1:
        reasons.append("mixed-matches")
    return reasons


def read_v2(files, approved_manifest, check=lambda: None):
    """Validate an in-memory v2 file set against an externally pinned manifest digest.

    Returns a result dict with pairs, per-row dispositions and aggregate counts.
    Any mismatch raises; nothing partial is returned. Disk mode is not implemented
    in this draft (it would reuse the v1 private-file guards).
    """
    check()
    need(isinstance(files, dict) and set(files) == {F.MANIFEST, *F.FILES}, "inventory")
    need(F.digest(files[F.MANIFEST]) == approved_manifest, "manifest pin (external)")
    manifest = parse_stream(files[F.MANIFEST], F.MANIFEST)
    need(len(manifest) == 1, "manifest single line")
    m = manifest[0]
    need(set(m) == MANIFEST_FIELDS, "manifest fields")
    need(m["schema"] == F.SCHEMA and m["split"] == F.SPLIT, "schema/split")
    need(m["eligibility"] == F.ELIGIBILITY, "eligibility (draft refuses live markers)")
    _check_target(m["target"])
    need(type(m["max_tactic_chars"]) is int and m["max_tactic_chars"] == F.MAX_TACTIC,
         "max_tactic_chars")
    need(is_hex(m["recipe"]), "recipe")
    need(isinstance(m["files"], dict) and set(m["files"]) == set(F.FILES), "files map")
    need(type(m["count"]) is int and m["count"] > 0, "count")
    need(type(m["occurrences"]) is int and m["occurrences"] >= m["count"], "occurrences")
    need(isinstance(m["classes"], dict) and set(m["classes"]) == set(CLASSES)
         and all(type(v) is int and v >= 0 for v in m["classes"].values()), "classes")
    pairs = parse_stream(files[F.PAIRS], F.PAIRS)
    evs = parse_stream(files[F.EVIDENCE], F.EVIDENCE)
    need(len(pairs) == len(evs) == m["count"], "aligned row counts")
    need(F.digest(files[F.PAIRS]) == m["files"][F.PAIRS]
         and F.digest(files[F.EVIDENCE]) == m["files"][F.EVIDENCE], "stream digests")
    seen_ids = set()
    goal_family = {}
    decl_family = {}
    classes = {c: 0 for c in CLASSES}
    occurrences = 0
    rows = []
    family_origins = {}
    for prow, erow in zip(pairs, evs):
        check()
        goals, tactic = _check_pair(prow)
        need("id" not in erow, "id alias rejected; the v2 wire key is pair_id")
        need(set(erow) == EVIDENCE_FIELDS, "evidence fields")
        need(erow["pair_id"] == prow["pair_id"], "aligned evidence pair_id")
        need(prow["pair_id"] not in seen_ids, "duplicate pair id")
        seen_ids.add(prow["pair_id"])
        need(erow["class"] in CLASSES, "class")
        need(is_hex(erow["family"]), "family reference")
        origins = erow["origins"]
        need(isinstance(origins, list) and origins, "origins nonempty")
        need([o["occurrence"] for o in origins] == sorted(o["occurrence"] for o in origins)
             if all(isinstance(o, dict) and "occurrence" in o for o in origins) else False,
             "origins sorted by occurrence")
        checked = [_check_origin(o) for o in origins]
        # Family consistency: exact goal array and every member declaration, including
        # non-primary origins (v2 is strictly stronger than v1 here).
        gkey = tuple(goals)
        need(goal_family.setdefault(gkey, erow["family"]) == erow["family"],
             "family conflict for exact goal array")
        for o in checked:
            need(decl_family.setdefault(o["declaration"], erow["family"]) == erow["family"],
                 "family conflict for member declaration")
        classes[erow["class"]] += 1
        occurrences += len(checked)
        family_origins.setdefault(erow["family"], []).extend(checked)
        rows.append(dict(pair_id=prow["pair_id"], goals=goals, tactic=tactic,
                         class_=erow["class"], family=erow["family"]))
    need(classes == m["classes"], "class denominator")
    need(occurrences == m["occurrences"], "occurrences denominator")
    check()
    # Family-level chronology dispositions (Euler family_disposition semantics):
    # every row of a family carries its family's single disposition.
    families = {fam: family_disposition(origins)
                for fam, origins in family_origins.items()}
    for r in rows:
        r["family_disposition"] = families[r["family"]]
    after_pin = sum(1 for origins in family_origins.values() for o in origins
                    if o["source_date_status"] == "after-pin")
    held_families = sum(1 for d in families.values() if d in ("excluded", "pending"))
    return dict(schema=m["schema"], count=m["count"], occurrences=occurrences,
                classes=classes, rows=rows, families=families,
                held_families=held_families, after_pin_origins=after_pin,
                # After-pin dates are provenance only and never gate, so aligning
                # to Euler's rule loses no additional rows to date conservatism.
                extra_conservative_date_loss=0,
                pending_reasons={fam: _pending_reasons(origins)
                                 for fam, origins in family_origins.items()
                                 if families[fam] == "pending"},
                dispositions={d: sum(1 for x in families.values() if x == d)
                              for d in ("continue", "dev-label", "pending", "excluded")})


def encode_model_input(goals, tactic, char_to_id, limit=F.GOAL_LIMIT):
    """Draft GSEP model encoding, aligned to Science handoff §8b (main 59ef6db,
    owner-approved 2026-12-24 13:55 CET): ONE encoder maps an ordered goal list
    and a tactic to [c(g1) … GSEP c(g2) …] SEP [c(tactic)] EOS. The goal part is
    left-truncated to the last `limit` positions with GSEP counted as one
    position; unknown characters map to UNK; a single-goal row produces no
    GSEP. Training and search use this same function (byte-identical
    serialization); a pre-joined string is rejected — the search harness passes
    the REPL's ordered goal list, never a pre-joined string. Control IDs follow
    the historical trainer convention PAD, SEP, EOS, UNK = 0..3 plus GSEP
    (F.CONTROLS), pending the freeze-time pin. Draft only; live use refused.
    """
    need(isinstance(goals, list) and all(isinstance(g, str) for g in goals),
         "ordered goal list required (pre-joined strings rejected)")
    need(isinstance(tactic, str), "tactic must be a string")
    unk = F.CONTROLS.index("UNK")
    ids = []
    for i, g in enumerate(goals):
        if i:
            ids.append(F.GSEP)
        ids.extend(char_to_id.get(c, unk) for c in g)
    if len(ids) > limit:
        ids = ids[-limit:]  # left-truncate the goal part; GSEP counted
    ids.append(F.CONTROLS.index("SEP"))
    ids.extend(char_to_id.get(c, unk) for c in tactic)
    ids.append(F.CONTROLS.index("EOS"))
    return ids


def projection_report(rows, limit=F.GOAL_LIMIT):
    """Last-N projection audit over GSEP-joined goal sequences (draft semantics).

    For each row computes the projected token sequence; reports goal-and-tactic
    collision groups (distinct full goal arrays with identical projection AND
    identical tactic) separately from goal-only collision groups (identical
    projection with the tactic ignored), leading goals lost, and main goal cut
    in part vs lost entirely. This implements the check-in 20/21 reporting
    requirements (Ribeiro's collision finding, Euler's suffix/leading-goal
    measurement) and the f1a60be static-review separation request.
    """
    def tokens(goals):
        out = []
        for i, g in enumerate(goals):
            if i:
                out.append(("GSEP",))
            out.extend(("c", ch) for ch in g)
        return out

    groups = {}
    goal_only_groups = {}
    report = []
    for r in rows:
        toks = tokens(r["goals"])
        proj = tuple(toks[-limit:]) if len(toks) > limit else tuple(toks)
        cut = max(0, len(toks) - limit)
        leading_lost = 0
        main_cut = main_lost = False
        pos = 0
        for i, g in enumerate(r["goals"]):
            span = len(g) + (1 if i else 0)
            if pos + span <= cut:
                leading_lost += 1
                if i == 0:
                    main_lost = True
            elif pos < cut < pos + span and i == 0:
                main_cut = True
            pos += span
        key = (proj, r["tactic"])
        groups.setdefault(key, set()).add(tuple(r["goals"]))
        goal_only_groups.setdefault(proj, set()).add(tuple(r["goals"]))
        report.append(dict(pair_id=r["pair_id"], projected_positions=len(proj),
                           leading_goals_lost=leading_lost,
                           main_goal_cut_in_part=main_cut, main_goal_lost=main_lost))
    # Ribeiro f1a60be static review, issue 2: goal-only projection collisions
    # (distinct goal arrays, identical projection, tactic ignored) are counted
    # separately from goal-and-tactic collisions.
    collisions = [sorted(g) for g in groups.values() if len(g) > 1]
    goal_only_collisions = [sorted(g) for g in goal_only_groups.values() if len(g) > 1]
    return dict(rows=report, collision_groups=collisions,
                goal_only_collision_groups=goal_only_collisions,
                distinct_full_arrays=len({tuple(r["goals"]) for r in rows}),
                distinct_projections=len(goal_only_groups),
                distinct_projection_tactic_pairs=len(groups))
