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

PAIR_FIELDS = {"id", "goals", "goal_count", "goal_utf8_bytes", "tactic"}
EVIDENCE_FIELDS = {"id", "class", "family", "origins"}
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


def _check_pair(row):
    need(set(row) <= PAIR_FIELDS | {"v1_id"} and PAIR_FIELDS <= set(row), "pair fields")
    goals = row["goals"]
    need(isinstance(goals, list) and goals, "empty goals array")
    need(all(isinstance(g, str) and g and "\x00" not in g for g in goals), "goal strings")
    count = row["goal_count"]
    need(type(count) is int and count == len(goals), "goal_count (booleans rejected)")
    widths = row["goal_utf8_bytes"]
    need(isinstance(widths, list) and len(widths) == count, "goal_utf8_bytes length")
    need(all(type(w) is int and w == len(g.encode("utf-8")) for g, w in zip(goals, widths)),
         "goal_utf8_bytes values")
    tactic = row["tactic"]
    need(isinstance(tactic, str) and tactic and tactic == tactic.strip()
         and len(tactic) <= F.MAX_TACTIC and "\x00" not in tactic, "tactic surface")
    need(row["id"] == F.pair_id(goals, tactic), "pair identity")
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


def _disposition(origin):
    """Draft disposition per origin. Missing/held values never pass as 'none'."""
    match = origin["target_family_match"]
    if match == "benchmark":
        return "excluded"
    if match == "chrono":
        return "pending-outside-v0.1"
    if match == "unresolved":
        return "pending"
    if match == "dev":
        return "dev-label"
    # match == "none": family exposure clear; date is provenance only. An after-pin
    # date is a conservative, reported supply loss, never the chronology guarantee.
    if origin["source_date_status"] == "after-pin":
        return "date-held-conservative"
    if origin["source_date_status"] == "unresolved":
        return "pending"
    return "continue"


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
    for prow, erow in zip(pairs, evs):
        check()
        goals, tactic = _check_pair(prow)
        need(set(erow) == EVIDENCE_FIELDS, "evidence fields")
        need(erow["id"] == prow["id"], "aligned evidence id")
        need(prow["id"] not in seen_ids, "duplicate pair id")
        seen_ids.add(prow["id"])
        need(erow["class"] in CLASSES, "class")
        need(is_hex(erow["family"]), "family reference")
        origins = erow["origins"]
        need(isinstance(origins, list) and origins, "origins nonempty")
        need([o["occurrence"] for o in origins] == sorted(o["occurrence"] for o in origins)
             if all(isinstance(o, dict) and "occurrence" in o for o in origins) else False,
             "origins sorted by occurrence")
        checked = [_check_origin(o) for o in origins]
        dispositions = [_disposition(o) for o in checked]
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
        rows.append(dict(id=prow["id"], goals=goals, tactic=tactic,
                         class_=erow["class"], family=erow["family"],
                         dispositions=dispositions))
    need(classes == m["classes"], "class denominator")
    need(occurrences == m["occurrences"], "occurrences denominator")
    check()
    held = sum(1 for r in rows for d in r["dispositions"] if d != "continue")
    return dict(schema=m["schema"], count=m["count"], occurrences=occurrences,
                classes=classes, rows=rows, held_origins=held,
                dispositions={d: sum(1 for r in rows for x in r["dispositions"] if x == d)
                              for d in ("continue", "dev-label", "date-held-conservative",
                                        "pending", "pending-outside-v0.1", "excluded")})


def encode_model_input(goals, tactic, char_to_id):
    """Draft GSEP model encoding: goals joined by the reserved GSEP token, then SEP,
    tactic, EOS. GSEP counts as one position. char_to_id maps characters to IDs;
    control IDs come from F.CONTROLS. Returns the ID list."""
    ids = []
    for i, g in enumerate(goals):
        if i:
            ids.append(F.GSEP)
        ids.extend(char_to_id[c] for c in g)
    ids.append(F.CONTROLS.index("SEP"))
    ids.extend(char_to_id[c] for c in tactic)
    ids.append(F.CONTROLS.index("EOS"))
    return ids


def projection_report(rows, limit=F.GOAL_LIMIT):
    """Last-N projection audit over GSEP-joined goal sequences (draft semantics).

    For each row computes the projected token sequence; reports collision groups
    (distinct full goal arrays with identical projection AND identical tactic),
    leading goals lost, and main goal cut in part vs lost entirely. This implements
    the check-in 20/21 reporting requirements (Ribeiro's collision finding, Euler's
    suffix/leading-goal measurement).
    """
    def tokens(goals):
        out = []
        for i, g in enumerate(goals):
            if i:
                out.append(("GSEP",))
            out.extend(("c", ch) for ch in g)
        return out

    groups = {}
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
        report.append(dict(id=r["id"], projected_positions=len(proj),
                           leading_goals_lost=leading_lost,
                           main_goal_cut_in_part=main_cut, main_goal_lost=main_lost))
    collisions = [sorted(g) for g in groups.values() if len(g) > 1]
    return dict(rows=report, collision_groups=collisions,
                distinct_full_arrays=len({tuple(r["goals"]) for r in rows}),
                distinct_projections=len(groups))
