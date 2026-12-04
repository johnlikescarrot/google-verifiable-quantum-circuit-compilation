from pathlib import Path
import json,hashlib
base=Path('/home/user/work/out/analysis');d=json.loads((base/'norm15_tensor.json').read_text());q=json.loads((base/'quotient_best.json').read_text());A=d['A'];C=d['C'];P=q['P'];T=q['T'];terms=q['replacement_terms'];dot=lambda a,b:(a&b).bit_count()&1

def tensor(ts):
 z=0
 for a,b,c in ts:
  for i in range(6):
   for j in range(6):
    for k in range(4):
     if a>>i&1 and b>>j&1 and c>>k&1:z^=1<<(24*i+4*j+k)
 return z
orig=[(a,b,sum(dot(p,c)<<i for i,p in enumerate(P))) for a,b,c in d['terms']];assert tensor(orig)==tensor(terms)
out=[]
def cx(a,b):out.append(f'CX q{a} q{b}\n')
cx(852,C[0]);cx(886,C[1]);L=d['linear']
for j,p in enumerate(P):
 m=0
 for k in range(6):
  if p>>k&1:m^=L[k]
 for i,a in enumerate(A):
  if m>>i&1:cx(a,C[j+2])
for a,b,c in terms:
 aa=[A[i] for i in range(6) if a>>i&1];bb=[A[6+i] for i in range(6) if b>>i&1];cc=[C[2+i] for i in range(4) if c>>i&1];pre=[]
 for x in aa[1:]:pre.append((x,aa[0]))
 for x in bb[1:]:pre.append((x,bb[0]))
 for x in cc[1:]:pre.append((cc[0],x))
 for x,y in pre:cx(x,y)
 out.append(f'CCX q{aa[0]} q{bb[0]} q{cc[0]}\n')
 for x,y in reversed(pre):cx(x,y)
# Row-reducing T applies T^-1 to z=T*y.
r=T.copy();ops=[]
for col in range(6):
 pivot=next(k for k in range(col,6) if r[k]>>col&1)
 if pivot!=col:r[pivot],r[col]=r[col],r[pivot];out.append(f'SWAP q{C[pivot]} q{C[col]}\n');ops.append(['SWAP',pivot,col])
 for k in range(6):
  if k!=col and r[k]>>col&1:r[k]^=r[col];cx(C[col],C[k]);ops.append(['CX',col,k])
assert r==[1<<i for i in range(6)]
cx(C[1],852);cx(C[5],852);cx(C[2],886);cx(C[4],886)
ls=(base/'g15_original.kmx').read_text().splitlines(True);body=[]
for i,l in enumerate(ls,1):
 if i==5029:body.append('CX q889 q852\n')
 if i==5031:body.append('CX q885 q886\n')
 if i==12059:body.extend(out)
 if 12059<=i<12278:continue
 body.append(l)
cand=Path('/home/user/work/out/candidates/cache2_v2_g15');cand.mkdir(exist_ok=True);(cand/'replacement.kmx').write_text(''.join(body));(cand/'norm_kernel.kmx').write_text(''.join(out));(cand/'proof.json').write_text(json.dumps({'original_toffolis':1368,'replacement_toffolis':1368-15+len(terms),'saving':15-len(terms),'qubit_increase':0,'output_basis_rows':T,'output_inverse_operations':ops,'original_projected_terms':orig,'replacement_terms':terms,'exact_tensor_equal':True,'norm_linear_masks':L,'splice_half_open':[1106770,1157106],'replacement_sha256':hashlib.sha256(''.join(body).encode()).hexdigest()},indent=2));print('saving',15-len(terms),flush=True)
