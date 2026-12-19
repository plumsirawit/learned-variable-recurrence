"""E16 survey. Strict text alignment only. No upstream code is evaluated."""
from collections import Counter
from datetime import datetime,timezone
import json
import re
import time
import pyarrow.parquet as pq

from lean_corpus.adapters.records import code_block,Unsupported
from lean_corpus.common import identity,text,digest
from lean_corpus.deduplicate import merge
from lean_corpus.schema import validate,write_tables,read_tables
from .acquire_external import DEST,MANIFEST,check
from .control import SHARED,ROOT,atomic,start,blocked
from .data import sha,overlap_index
from .valid import files

HINT={'Lean-Workbook':'4.8.0-rc1','NuminaMath-LEAN':'4.15.0','SFT_dataset_v2':'unspecified'}
BLOCK=re.compile(r'(?i)putnam|mini[._ -]?f2f|proofnet|aimo[._ -]?test|mathd_(?:algebra|numbertheory)|imo_\d{4}_p')
ADMIT=re.compile(r'\b(?:sorry|admit|sorryAx|axiom|unsafe|native_decide|run_tac)\b')
DECL=re.compile(r'(?m)^\s*(?:theorem|lemma)\s+([\w.\'₀-₉]+)\b')
# Only feed fixed single-call tactics and scalar algebraic tokens to the separate checker.
TACTICS={'ring','norm_num','linarith','nlinarith','omega','positivity','rfl','simp','ring_nf','decide'}
SCALAR=re.compile(r"(?:[a-z₀-₉0-9']|[ℝℚℤℕ]|[ \t\n()+*/=⟨⟩<>≤≥≠∧∨↔→{},:^\-])+")


def scalar(statement,proof):
    if proof not in TACTICS:
        return None
    m=re.fullmatch(r'\s*(?:import Mathlib\s+)?theorem\s+([A-Za-z_][A-Za-z0-9_]{0,100})\s+(.+?)\s*:=\s*by\s*(?:sorry)?\s*',statement,re.S)
    if not m or len(m[2])>480 or not SCALAR.fullmatch(m[2]):
        return None
    # No multi-letter names, commands, comments, nested assignments, or source layout.
    if re.search(r"[a-z][₀-₉0-9']*[a-z]|[0-9]{8}|--|/-|-/|:=|\^\s*\d{3}",m[2]):
        return None
    return m[1],' '.join(m[2].split()),proof


def parse(label,row):
    if label=='SFT_dataset_v2':
        msgs=row['messages']
        if [m['role'] for m in msgs]!=['user','assistant']:
            raise Unsupported('conversation')
        src=code_block(msgs[0]['content'])
        try:
            ys=[('assistant',code_block(msgs[1]['content']))]
        except Unsupported:
            ys=[('ambiguous','')]
    else:
        src=row['formal_statement']
        ys=([('tactic',row.get('tactic'))] if label=='Lean-Workbook'
            else [(k,row.get(k)) for k in ['formal_ground_truth','formal_proof']])
    src=text(src or '').strip()
    matches=list(DECL.finditer(src))
    if len(matches)!=1 or not re.search(r':=\s*by\s*(?:sorry)?\s*$',src):
        raise Unsupported('header')
    header=re.sub(r'\s*(?:sorry)?\s*$','',src)
    start_at=matches[0].start()
    body=header[start_at:].strip()
    if body.count(':=')!=1:
        raise Unsupported('nested_assignment')
    return header,matches[0][1],body,ys


def align(body,tac,field):
    if not tac:
        return None
    if field=='tactic':
        return text(tac).strip()
    # No proof edits. Compare the entire declaration through 'by' modulo whitespace.
    matches=list(DECL.finditer(tac))
    if len(matches)!=1:
        return None
    suffix=text(tac)[matches[0].start():]
    sep=re.search(r':=\s*by\b',suffix)
    if not sep or suffix[:sep.end()].split()!=body.split():
        return None
    return suffix[sep.end():].rstrip()


def screen():
    raw=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(raw)!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('dev changed')
    dev=list(map(json.loads,raw.splitlines()))
    mini=[dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in files()]
    return overlap_index(dev+mini)


def fenced(body,response,counts):
    """Sensitivity analysis on exactly one distinct, aligned textual proof."""
    blocks=re.findall(r"^```(?:lean4?|Lean4?)[ \t]*\r?\n(.*?)^```[ \t]*\r?$",response,re.M|re.S)
    counts['fences']+=len(blocks)
    counts['multifence_headers']+=int(len(blocks)>1)
    choices={}
    for j,block in enumerate(blocks):
        block=text(block).strip()
        proof=align(body,block,'assistant')
        if not proof or not proof.strip():
            counts['fence_unaligned']+=1
        elif ADMIT.search(block):
            counts['fence_prohibited']+=1
        else:
            choices.setdefault(proof,[]).append((j,block))
    if len(choices)!=1:
        counts['conflict' if choices else 'no_match']+=1
        return []
    return [(f'assistant/fence{j}',block) for j,block in next(iter(choices.values()))]


def survey(r,overlaps,secondary=False):
    before=time.monotonic()
    path=DEST/r['repo']/r['revision']/r['path']
    check(r,path)
    label=r['repo'].split('/')[-1]
    env=dict(source=label,reported_mathlib=HINT[label],resolved=False,
             policy='text-only upstream environment, execution prohibited')
    eid=identity('environment',env)
    sid=identity('source',r)
    tables=dict(problems=[],proofs=[],provenance=[dict(id=sid,dataset_name=r['repo'],
        revision=r['revision'],manifest_hash=digest(r),license_refs=['Apache-2.0','README.md'],
        acquired_at=datetime.fromtimestamp(path.stat().st_mtime,tz=timezone.utc))])
    counts=Counter()
    subjects=set()
    proposals=[]
    f=pq.ParquetFile(path)
    for batch in f.iter_batches(batch_size=256,use_threads=False):
        if blocked():
            raise SystemExit('paused')
        for row in batch.to_pylist():
            i=counts['raw']
            if i%10000==0:
                print(label,i,round(time.monotonic()-before,2),flush=True)
            counts['raw']+=1
            if BLOCK.search(str(row)):
                counts['blocked_label']+=1
                continue
            try:
                header,name,body,ys=parse(label,row)
            except Unsupported as e:
                counts['bad_'+str(e).split(':')[0][:35]]+=1
                continue
            statement=body[DECL.search(body).end():].rsplit(':=',1)[0].strip()
            if overlaps(statement):
                counts['near_dev']+=1
                continue
            counts['accepted_headers']+=1
            subjects.add(sha(' '.join(statement.split()).encode()))
            src=header+' sorry'
            pid=identity('problem',dict(source=src,target=name,environment=eid))
            def ref(field):
                return [dict(source_id=sid,upstream_id=None,location=f"{r['path']}#row={i}/{field}")]
            tables['problems'].append(dict(id=pid,formal_statement=src,informal_statement=None,
                target_name=name,environment_id=eid,source_refs=ref('statement')))
            if secondary:
                ys=fenced(body,row['messages'][-1]['content'],counts)
            for field,candidate in ys:
                if field=='ambiguous':
                    counts['ambiguous']+=1
                    continue
                if not candidate:
                    continue
                counts['nonempty_attempts']+=1
                proof=align(body,candidate,field)
                if not proof or not proof.strip():
                    counts['unaligned']+=1
                    continue
                if ADMIT.search(proof):
                    counts['admission_or_forbidden']+=1
                term='by\n  '+proof.replace('\n','\n  ') if field=='tactic' else 'by'+proof
                ident=identity('proof',dict(problem=pid,term=term))
                tables['proofs'].append(dict(id=ident,problem_id=pid,formal_proof=term,
                    informal_proof=None,verification_status='unverified',source_refs=ref(field)))
                example=scalar(header,proof.strip())
                if example:
                    proposals.append([ident,pid,*example])
    validate(tables,unique=False)
    merged,stats=merge(tables)
    validate(merged)
    dest=DEST/('survey-fences' if secondary else 'survey-v2')/label
    write_tables(dest,merged)
    validate(read_tables(dest))
    atomic(dest/'scalar.json',json.dumps(proposals))
    atomic(dest/'source.json',json.dumps(dict(environment=env,artifact=r)))
    result=dict(counts=counts,before=stats['before'],after=stats['after'],unique_surfaces=len(subjects),
                scalar=len(proposals),seconds=time.monotonic()-before)
    atomic(dest/'summary.json',json.dumps(result,indent=2))
    print(label,result,flush=True)


if __name__=='__main__':
    start()
    import sys
    secondary=sys.argv[1:]==['fences']
    overlaps=screen()
    for r in json.loads(MANIFEST.read_text()):
        if r['path'].endswith('.parquet'):
            if not secondary or r['repo'].endswith('/SFT_dataset_v2'):
                survey(r,overlaps,secondary)
