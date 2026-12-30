#!/usr/bin/env python3
"""Learning pilot 1 (director aea628e6): build the ALL and ATOM training views of the historical train split from
LVR-FormalMath v0.4 (pairs + raw; byte-identical to v0.3.2). CPU only, no Lean.

Model view (both views, identical): ordered goals joined with "\\n"; tactic .strip(); rows with an empty goal list or
empty tactic dropped; tactics over 192 raw characters dropped (C0/v0.3.2 model view; v0.3.2 chunked them instead -
stated deviation); in ATOM the rule applies to the emitted text, so a long container still yields its head. No deduplication (v0.3.2 trains every row).

ALL  = every train-split pair row (fragments, wrappers and steps), as v0.3.2 trains.
ATOM = one REPL-style step per row:
  leaf      a tactic-kind row with no other step strictly inside its span;
  oneline   a single-line container (e.g. `t <;> s`, `exact f (by simp)`, `have h : T := by simp`), kept whole;
  head      a multi-line `have`/`haveI`/`suffices`/`obtain`/`replace` container with an explicit type: the text before its
            depth-0 `:=` / `by` (e.g. `have h : T`), at the container's goals-before;
  calc      a `calc` container, kept whole (already <= 192 characters);
  dropped   other multi-line containers, `·` focus blocks, `classical`, fragments and wrappers (counted).
ATOM v1.1 (director Addendum 6 §3(1), auditor note 2026-12-30_gemini_neon_v06_data.md §1), opt-in flag --v11; without
it the output is ATOM v1 exactly as Pilot 1 ran (byte-identical files):
  - every Lean.Parser.Term.* kind is not a step (no ATOM row, and it no longer makes its enclosing tactic a container);
  - kinds then / else / Lean.Parser.Termination.decreasingBy, bare punctuation kinds (no alphanumeric character) and
    sorry / admit rows are not steps;
  - exact-span ties: of several step rows with the same (file, start, end), only the lowest ordinal is kept.
  views_stats.json counts then also have v11_<reason>|<kind>: v1 step rows excluded by the v1.1 rules (the net change
  in emitted ATOM rows is the n difference against a v1 build).
Usage: lp_views.py OUTDIR [--v11]   -> OUTDIR/{train,dev}_{all,atom}.jsonl.gz, OUTDIR/views_stats.json (train split for
training; dev split for NLL only - the 710 dev-panel files are in the dev split, so dev pairs are never trained on)
"""
import sys, glob, json, gzip, collections, re, hashlib
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import pyarrow.parquet as pq, pyarrow as pa
from st_cut import _scan

FM = '/tmp/lvr-spongn/formalmath_v04'
WRAP = {'Lean.Parser.Tactic.tacticSeq', 'Lean.Parser.Tactic.tacticSeq1Indented', 'Lean.Parser.Term.byTactic',
        'Lean.Parser.Tactic.tacticSeqBracketed', 'Lean.Parser.Tactic.Conv.convSeq',
        'Lean.Parser.Tactic.Conv.convSeq1Indented', 'Lean.Parser.Tactic.Conv.convSeqBracketed'}
TACPFX = ('Lean.Parser.Tactic.', 'Mathlib.Tactic.', 'Lean.Elab.Tactic.', 'Batteries.Tactic.', 'Aesop.', 'Lean.cdot',
          'Std.Tactic.', 'Lean.Parser.Term.', 'Mathlib.', 'Lean.calc', 'Lean.Parser.Command.', 'Lean.')
HEAD_KW = ('have', 'haveI', 'suffices', 'obtain', 'replace')


V11 = False
V11_KINDS = {'then', 'else', 'Lean.Parser.Termination.decreasingBy', 'sorry', 'admit',
             'Lean.Parser.Tactic.tacticSorry', 'Lean.Parser.Tactic.tacticAdmit'}


def isstep_v1(k):
    return k not in WRAP and k not in ('Lean.cdotTk', 'by', 'null', 'ident') and (k.startswith(TACPFX) or k.startswith('«tactic'))


def v11_reason(k, t=None):
    """Why ATOM v1.1 removes a v1 step kind (None: kept)."""
    if k.startswith('Lean.Parser.Term.'):
        return 'term_kind'
    if k in V11_KINDS:
        return 'keyword_termination_sorry'
    if not any(c.isalnum() for c in k):
        return 'bare_punctuation'
    if t is not None and t.strip() in ('sorry', 'admit'):
        return 'keyword_termination_sorry'
    return None


def isstep(k):
    return isstep_v1(k) and not (V11 and v11_reason(k) is not None)


def head_of(t):
    """`have h : T := by ...` -> `have h : T`; None if there is no depth-0 type annotation before := / by."""
    first = re.split(r'\s', t, 1)[0]
    if first not in HEAD_KW:
        return None
    depth, code = _scan(t)
    colon = None
    for i, ch in enumerate(t):
        if not code[i] or depth[i] != 0:
            continue
        if t.startswith(':=', i) or (t.startswith('by', i) and (i == 0 or not (t[i-1].isalnum() or t[i-1] in "_'.")) and
                                     (i + 2 == len(t) or not (t[i+2].isalnum() or t[i+2] in "_'"))):
            if colon is None:
                return None
            h = t[:i].rstrip()
            return h if len(h) > len(first) else None
        if ch == ':' and not t.startswith(':=', i) and colon is None:
            colon = i
    return None


def main(outdir):
    P = pa.concat_tables([pq.read_table(f, columns=['file', 'ordinal', 'goals', 'tactic', 'lvr_historical_split'])
                          for f in sorted(glob.glob(FM + '/pairs/*'))])
    R = pa.concat_tables([pq.read_table(f, columns=['file', 'ordinal', 'start', 'end', 'kind', 'original'])
                          for f in sorted(glob.glob(FM + '/raw/*'))])
    raw = {}
    for f, o, s, e, k, og in zip(*[R.column(c).to_pylist() for c in ['file', 'ordinal', 'start', 'end', 'kind', 'original']]):
        if og:
            raw[(f, o)] = ((s['line'], s['column']), (e['line'], e['column']), k)
    files = P.column('file').to_pylist(); ords = P.column('ordinal').to_pylist()
    goals = P.column('goals').to_pylist(); tacs = P.column('tactic').to_pylist(); spl = P.column('lvr_historical_split').to_pylist()
    byf = collections.defaultdict(list)
    tie_dup = set()
    for i, (f, o) in enumerate(zip(files, ords)):
        s, e, k = raw[(f, o)]
        if isstep(k) and not (V11 and (tacs[i] or '').strip() in ('sorry', 'admit')):
            byf[f].append((s, e, i))
    if V11:                                   # exact-span ties: keep the lowest ordinal per (file, start, end)
        for f, L in byf.items():
            best = {}
            for s, e, i in L:
                if (s, e) not in best or ords[i] < ords[best[(s, e)]]:
                    best[(s, e)] = i
            keep = set(best.values()); tie_dup |= {i for _, _, i in L if i not in keep}
            byf[f] = [x for x in L if x[2] in keep]
    child = collections.Counter()
    for f, L in byf.items():
        L.sort(key=lambda x: (x[0], (-x[1][0], -x[1][1])))
        st = []
        for s, e, i in L:
            while st and not (st[-1][0] <= s and e <= st[-1][1]):
                st.pop()
            for a in st:                      # every strictly larger enclosing step gets a child
                if (a[0], a[1]) != (s, e):
                    child[a[2]] += 1
            st.append((s, e, i))
    res = {}
    for split in ('train', 'dev'):
        res[split] = build(split, spl, goals, tacs, raw, files, ords, child, outdir, tie_dup)
    json.dump(res, open(f'{outdir}/views_stats.json', 'w'), indent=1)
    print(json.dumps(res, indent=1))


def build(split, spl, goals, tacs, raw, files, ords, child, outdir, tie_dup=frozenset()):
    C = collections.Counter(); ALL, ATOM = [], []
    for i in range(len(tacs)):
        if spl[i] != split:
            continue
        C['rows'] += 1
        g = '\n'.join(goals[i] or []); t = tacs[i] or ''
        if not g.strip() or not t.strip():
            C['drop_empty'] += 1; continue
        t = t.strip()
        if len(tacs[i]) <= 192:
            ALL.append((g, t))
        else:
            C['all_drop_gt192'] += 1
        k = raw[(files[i], ords[i])][2]
        if len(tacs[i]) > 192 and not (isstep(k) and child[i] and '\n' in t and head_of(t) is not None):
            C['atom_drop_gt192'] += 1; continue          # the 192 rule applies to the emitted text: a long container
                                                          # can still contribute its (short) head
        if V11 and isstep_v1(k) and (v11_reason(k, t) is not None or i in tie_dup):
            C['atom_drop_v11'] += 1
            C['v11_' + ('tie_dup' if v11_reason(k, t) is None else v11_reason(k, t)) + '|' + k] += 1; continue
        if not isstep(k):
            C['atom_drop_fragment_or_wrapper'] += 1; continue
        if not child[i]:
            ATOM.append((g, t)); C['atom_leaf'] += 1; continue
        if k in ('Lean.cdot', 'Lean.Parser.Tactic.classical'):
            C['atom_drop_cdot_classical'] += 1; continue
        if 'calc' in k.lower():
            ATOM.append((g, t)); C['atom_calc'] += 1; continue
        if '\n' not in t:
            ATOM.append((g, t)); C['atom_oneline_container'] += 1; continue
        h = head_of(t)
        if h is not None and len(h) <= 192:
            ATOM.append((g, h)); C['atom_head'] += 1
            C['atom_head_' + h.split(None, 1)[0]] += 1; continue
        C['atom_drop_multiline_container'] += 1
    out = {}
    for name, V in (('all', ALL), ('atom', ATOM)):
        fn = f'{outdir}/{split}_{name}.jsonl.gz'
        with gzip.open(fn, 'wt') as fh:
            for g, t in V:
                fh.write(json.dumps({'goal': g, 'tactic': t}, ensure_ascii=False) + '\n')
        gl = [min(len(g), 1200) for g, _ in V]; tl = [len(t) for _, t in V]
        out[name] = {'n': len(V), 'mean_goal_chars_cut1200': sum(gl) / len(V), 'mean_tactic_chars': sum(tl) / len(V),
                     'mean_positions': sum(a + b + 2 for a, b in zip(gl, tl)) / len(V),
                     'supervised_chars_per_pass': sum(b + 1 for b in tl),
                     'multiline_share': sum('\n' in t for _, t in V) / len(V),
                     'sha256': hashlib.sha256(open(fn, 'rb').read()).hexdigest()}
    out['counts'] = dict(C)
    return out


if __name__ == '__main__':
    V11 = '--v11' in sys.argv
    main(sys.argv[1])
