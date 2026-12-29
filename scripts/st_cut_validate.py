import sys, glob, json, collections, random, importlib
sys.path.insert(0,'/home/c/spongn/Documents/learned-variable-recurrence/scripts')
import st_cut; importlib.reload(st_cut); cut=st_cut.cut
import pyarrow.parquet as pq, pyarrow as pa
FM='/tmp/lvr-spongn/formalmath_v04'
P=pa.concat_tables([pq.read_table(f, columns=['file','ordinal','tactic']) for f in sorted(glob.glob(FM+'/pairs/*'))])
R=pa.concat_tables([pq.read_table(f, columns=['file','ordinal','start','end','kind','original']) for f in sorted(glob.glob(FM+'/raw/*'))])
raw={}
for f,o,s,e,k,og in zip(*[R.column(c).to_pylist() for c in ['file','ordinal','start','end','kind','original']]):
    if og: raw[(f,o)]=((s['line'],s['column']),(e['line'],e['column']),k)
WRAP={'Lean.Parser.Tactic.Conv.convSeq','Lean.Parser.Tactic.Conv.convSeq1Indented','Lean.Parser.Tactic.Conv.convSeqBracketed','Lean.Parser.Tactic.tacticSeq','Lean.Parser.Tactic.tacticSeq1Indented','Lean.Parser.Term.byTactic','Lean.Parser.Tactic.tacticSeqBracketed'}
TACPFX=('Lean.Parser.Tactic.','Mathlib.Tactic.','Lean.Elab.Tactic.','Batteries.Tactic.','Aesop.','Lean.cdot','Std.Tactic.','Lean.Parser.Term.','Mathlib.','Lean.calc','Lean.Parser.Command.','Lean.')
isstep=lambda k: k not in WRAP and k not in ('Lean.cdotTk','by','null','ident') and (k.startswith(TACPFX) or k.startswith('«tactic'))
files=P.column('file').to_pylist(); ords=P.column('ordinal').to_pylist(); tacs=P.column('tactic').to_pylist()
byf=collections.defaultdict(list)
for i,(f,o) in enumerate(zip(files,ords)):
    s,e,k=raw[(f,o)]
    if isstep(k) or k=='Lean.Parser.Tactic.tacticSeq1Indented': byf[f].append((s,e,i,k))
def off(text, s0, pos):
    lines=text.split('\n'); L=pos[0]-s0[0]
    if L==0: return pos[1]-s0[1]
    return sum(len(x)+1 for x in lines[:L]) - s0[1]*0 + pos[1] if True else 0
res=collections.Counter(); bad=collections.defaultdict(list)
for f,L in byf.items():
    seqs=[x for x in L if x[3]=='Lean.Parser.Tactic.tacticSeq1Indented']
    steps=[x for x in L if x[3]!='Lean.Parser.Tactic.tacticSeq1Indented']
    steps.sort(key=lambda x:(x[0],(-x[1][0],-x[1][1])))
    for s,e,i,k in seqs:
        inside=[x for x in steps if s<=x[0] and x[1]<=e]
        top=[]; 
        for x in inside:
            if top and top[-1][0]<=x[0] and x[1]<=top[-1][1]: continue
            top.append(x)
        t=tacs[i]; got,c=cut(t)
        if len(top)>=2:
            ch=top[0]; lines=t.split('\n'); rel=ch[1][0]-s[0]
            o=(ch[1][1]-s[1]) if rel==0 else sum(len(x)+1 for x in lines[:rel])+ch[1][1]
            want=t[:o].rstrip()
            ok= c and st_cut._strip_comment(got).rstrip()==st_cut._strip_comment(want).rstrip()
            res['seq_multi_n']+=1; res['seq_multi_ok']+=ok
            if not ok and len(bad['seq_multi'])<400: bad['seq_multi'].append((t[:200],got[:120],want[:120]))
        elif len(top)==1:
            res['seq_single_n']+=1; ok=not c; res['seq_single_ok']+=ok
            if not ok and len(bad['seq_single'])<200: bad['seq_single'].append((t[:200],got[:120]))
    for s,e,i,k in steps:
        t=tacs[i]; c=cut(t)[1]
        g='step_classical' if k=='Lean.Parser.Tactic.classical' else 'step'
        kk=k.split('.')[-1]
        if kk in ('calc','calcTactic','conv','convLHS','convRHS','match','tacticMatch','Conv.conv') or 'match' in kk.lower() or 'conv' in kk.lower() or 'calc' in kk.lower(): res['BYKIND_'+kk+'_n']+=1; res['BYKIND_'+kk+'_ok']+=not c
        res[g+'_n']+=1; res[g+'_ok']+=not c
        if c and g=='step' and len(bad['step'])<400: bad['step'].append((k,t[:200],cut(t)[0][:100]))
out={k:v for k,v in res.items()}
for g in ('seq_multi','seq_single','step','step_classical'):
    if res[g+'_n']: out[g+'_agree']=res[g+'_ok']/res[g+'_n']
print(json.dumps(out,indent=1)); json.dump(out,open('/tmp/lvr-spongn/atomic_scope/validate_cut.json','w'),indent=1)
random.seed(0)
for g in ('seq_multi','step','seq_single'):
    print('==',g); [print('  ',repr(x)) for x in random.sample(bad[g],min(6,len(bad[g])))]
print(collections.Counter(k for k,_,_ in bad['step']).most_common(8))
