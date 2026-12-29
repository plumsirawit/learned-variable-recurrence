import sys, glob, json, collections
sys.path.insert(0,'/home/c/spongn/Documents/learned-variable-recurrence/scripts')
from st_cut import cut
import pyarrow.parquet as pq, pyarrow as pa
FM='/tmp/lvr-spongn/formalmath_v04'
P=pa.concat_tables([pq.read_table(f, columns=['file','ordinal','tactic']) for f in sorted(glob.glob(FM+'/pairs/*'))])
R=pa.concat_tables([pq.read_table(f, columns=['file','ordinal','start','end','kind','original']) for f in sorted(glob.glob(FM+'/raw/*'))])
raw={}
for f,o,s,e,k,og in zip(*[R.column(c).to_pylist() for c in ['file','ordinal','start','end','kind','original']]):
    if og: raw[(f,o)]=((s['line'],s['column']),(e['line'],e['column']),k)
WRAP={'Lean.Parser.Tactic.tacticSeq','Lean.Parser.Tactic.tacticSeq1Indented','Lean.Parser.Term.byTactic','Lean.Parser.Tactic.tacticSeqBracketed'}
TACPFX=('Lean.Parser.Tactic.','Mathlib.Tactic.','Lean.Elab.Tactic.','Batteries.Tactic.','Aesop.','Lean.cdot','Std.Tactic.','Lean.Parser.Term.','Mathlib.','Lean.calc','Lean.Parser.Command.','Lean.')
def cat(k):
    if k in WRAP: return 'wrapper'
    if k in ('Lean.cdotTk','by','null','ident') or not (k.startswith(TACPFX) or k.startswith('«tactic')): return 'fragment'
    return 'step'
files=P.column('file').to_pylist(); ords=P.column('ordinal').to_pylist(); tacs=P.column('tactic').to_pylist()
byf=collections.defaultdict(list); C=[]
for i,(f,o) in enumerate(zip(files,ords)):
    s,e,k=raw[(f,o)]; c=cat(k); C.append(c)
    if c=='step': byf[f].append((s,e,i))
child=[0]*len(tacs)
for f,L in byf.items():
    L.sort(key=lambda x:(x[0],(-x[1][0],-x[1][1]))); st=[]
    for s,e,i in L:
        while st and not (st[-1][0]<=s and e<=st[-1][1]): st.pop()
        if st and (st[-1][0],st[-1][1])!=(s,e): child[st[-1][2]]+=1
        st.append((s,e,i))
cnt=collections.Counter(); tot=collections.Counter()
for i,t in enumerate(tacs):
    g=C[i] if C[i]!='step' else ('step_container' if child[i] else 'step_atomic')
    tot[g]+=1; tot['all']+=1
    if cut(t)[1]: cnt[g]+=1; cnt['all']+=1
pairs={g:{'n':tot[g],'cut_share':cnt[g]/tot[g]} for g in tot}
cc=collections.Counter()
for f in glob.glob('/tmp/lvr-spongn/programme_s/stage1/ck*_S3_sd*/results_*.jsonl'):
    for l in open(f):
        for t in json.loads(l).get('root_cands') or []:
            cc['n']+=1; cc['cut']+=cut(t)[1]; cc['multiline']+='\n' in t
res={'pairs':pairs,'stage1_root_candidates':dict(cc),'stage1_cut_share':cc['cut']/cc['n']}
print(json.dumps(res,indent=1)); json.dump(res,open('/tmp/lvr-spongn/atomic_scope/scope_cut.json','w'),indent=1)
