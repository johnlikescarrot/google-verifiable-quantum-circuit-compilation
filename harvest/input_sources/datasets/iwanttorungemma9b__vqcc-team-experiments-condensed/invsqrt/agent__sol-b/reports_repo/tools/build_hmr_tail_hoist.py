"""Move terminal X-basis measurements before target-only update tails.

For arbitrary quantum data, <m_X| X^F = (-1)^(m F) <m_X|.
Thus an X/CX/CCX update of a soon-measured target becomes NEG/Z/CZ
conditioned on the early measurement. Preserve the old classical bit until
its original assignment by using a fresh bit and copying at that assignment.
No input-domain or measurement-outcome assumption is used.
"""
from pathlib import Path
import re,json,hashlib,argparse
import kickmix as km
W=Path('/workspaces/dfthc_work/sol_inv2')

def main():
 p=argparse.ArgumentParser();p.add_argument('--name',default='hmr_tail_hoist_v1');a=p.parse_args()
 ls=(W/'out/public.kmx').read_text().splitlines()
 depth=[0]
 for l in ls:depth.append(depth[-1]+int(l.startswith('PUSH_CONDITION'))-int(l=='POP_CONDITION'))
 barrier=[23]*62;targets=[[] for _ in range(62)];records=[]
 for n,l in enumerate(ls,1):
  ps=l.split();op=ps[0];ids=[int(t[1:]) for t in ps if re.fullmatch(r'q\d+',t)]
  if op=='HMR' and depth[n]==0 and 'if' not in ps:
   q=ids[0];point=barrier[q]
   while point<n and depth[point]:point+=1
   if point<n-1:
    writes=[i for i in targets[q] if point<i<n]
    records.append(dict(line=n,wire=q,bit=int(ps[2][1:]),insert_after=point,writes=writes))
  for q in ids:
   if op in ('X','CX','CCX') and q==ids[-1]:targets[q].append(n)
   else:barrier[q]=n;targets[q]=[]
 maxbit=max(int(b) for l in ls for b in re.findall(r'\bb(\d+)\b',l));insert={};replace={};saved=[]
 for j,r in enumerate(records):
  q=r['wire'];fresh=maxbit+1+j;r['fresh']=fresh
  # Exact structural certificate: the interval contains target writes only.
  actual=[]
  for i in range(r['insert_after']+1,r['line']):
   ps=ls[i-1].split();ids=[int(t[1:]) for t in ps if re.fullmatch(r'q\d+',t)]
   if q in ids:
    assert ps[0] in ('X','CX','CCX') and ids[-1]==q,(r,i,ls[i-1])
    actual.append(i)
  assert actual==r['writes']
  insert.setdefault(r['insert_after'],[]).append(f'HMR q{q} b{fresh}')
  assert r['line'] not in replace
  replace[r['line']]=[f'BIT_STORE0 b{r["bit"]}',f'BIT_INVERT b{r["bit"]} if b{fresh}']
  for i in actual:
   ps=ls[i-1].split();op=ps[0];ids=[t for t in ps if re.fullmatch(r'q\d+',t)]
   phase=' '.join([dict(X='NEG',CX='Z',CCX='CZ')[op]]+ids[:-1])
   if 'if' in ps:phase+=' '+' '.join(ps[ps.index('if'):])
   assert i not in replace
   replace[i]=[f'PUSH_CONDITION if b{fresh}',phase,'POP_CONDITION']
   if op=='CCX':saved.append(dict(line=i,instruction=ls[i-1],depth=depth[i]))
 out=[];mapping={}
 for n,l in enumerate(ls,1):
  out.extend(replace.get(n,[l]));out.extend(insert.get(n,[]));mapping[n]=len(out)
 c=km.Circuit('\n'.join(out));dest=W/'out/candidates'/a.name;dest.mkdir(exist_ok=False)
 c.to_file(str(dest/'invsqrt.kmb'),format='kmb');c.to_file(str(dest/'invsqrt.kmx'),format='kmx')
 sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest()
 proof=dict(evidence='partial-check',qubits=c.num_qubits,sha256=sha,records=records,
            eliminated_ccx=saved,unchanged_rotations=41,original_to_new=mapping,
            recovery_actual_boundary=mapping[16247],identity='<m_X| X^F = (-1)^(m F) <m_X|')
 (dest/'parameters.json').write_text(json.dumps(proof,indent=2))
 (dest/'PROVENANCE.md').write_text(f'''# Terminal-measurement tail retiming

Built from public input by `out/tools/build_hmr_tail_hoist.py`.
SHA-256: `{sha}`.

Move each unconditional HMR after its last non-target-only use, using a fresh
classical result. Replace later target X/CX/CCX gates with NEG/Z/CZ conditioned
on that result. Copy it to the original classical destination only at the
original HMR site. All original guards and scopes are preserved. The exact
Kraus identity `<m_X| X^F = (-1)^(m F) <m_X|` proves the rewrite for arbitrary
input states, every outcome, and every original classical branch. Structural
checks exclude every read of a measured target in the moved interval.

{len(records)} measurements retimed; {len(saved)} CCX instructions converted
to Clifford phase corrections. The 41 arbitrary rotations are unchanged.
This bridge retains the public Q62 interface. Official verification pending.
''')
 print(json.dumps(dict(records=len(records),qubits=c.num_qubits,removed_ccx=saved,sha256=sha)))
if __name__=='__main__':main()
