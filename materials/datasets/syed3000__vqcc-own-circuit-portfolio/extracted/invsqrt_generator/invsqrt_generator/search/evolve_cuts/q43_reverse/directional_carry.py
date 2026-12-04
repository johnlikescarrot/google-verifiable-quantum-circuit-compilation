"""Measure single-coordinate injection through repeated carry blocks, without assuming Clifford transport."""
from drop import *
N=4096;one=(1<<N)-1
pairs=[e for e in json.loads((H/'data_pairs.json').read_text()) if (9372<e['i']<16000 or 25500<e['i']<27900) and e['j']-e['i']<430 and e['pi']>.98 and .2<e['pj']<.8];sites={k for t in pairs for k in (t['i'],t['j'])};snap={}
def vis(i,o,q,b,recent,m,one):
 if i in sites:snap[i]=(q.copy(),b.copy(),m)
scan.run(N,371255,vis)
out=[]
for e in pairs:
 i,j=e['i'],e['j'];q,cl,src=snap[i];o=ops[i];a,b,t=o.qs;v=q[a]&q[b];m=snap[j][2]
 q=q.copy();q[t]^=v;newst=[one]+[src for _ in scope[i]]
 orig,flags0,sg=suffix(q,cl,one,i+1,j-1,random.Random(777),newst.copy())
 # Use in-segment random states (rather than full-trajectory snapshot), and late scope reconstructed from the active stack.
 st=newst.copy()
 # This light evaluator returns the late guard from the recomposed segment.
 _,_,_=suffix(q,cl,one,i+1,j-1,random.Random(777),st)
 m=st[-1]
 if ops[j].cond is not None:m&=flags0[ops[j].cond]
 if not m or m==one:continue
 bbase=Basis();bbase.add(m,-1)
 for z,x in enumerate(orig):bbase.add(x&m,z)
 n=0
 for d in range(43):
    qalt=q.copy();qalt[d]^=v
    alt,c,phase=suffix(qalt,cl,one,i+1,j-1,random.Random(777),newst.copy());dif=[(p^w)&m for p,w in zip(orig,alt)]
    nz=[k for k,z in enumerate(dif) if z]
    if not nz or any(dif[k]!=(v&m) for k in nz):continue
    # Output a genuinely new witness if the new physical state linearly exposes f but the old one did not.
    K=Basis();K.add(m,-1)
    for z,x in enumerate(alt):K.add(x&m,z)
    sol=K.sol(v&m)
    if (sol is not None and bbase.sol(v&m) is None) or nz==[ops[j].qs[-1]]:
        hit=dict(i=i,j=j,d=d,nz=nz,lin=sol,phase=((sg^phase)&m).bit_count(),weight=m.bit_count());out.append(hit);print(hit,flush=True);n+=1
 print('tested',i,j,n,flush=True)
(H/'directional_carry.json').write_text(json.dumps(out))
