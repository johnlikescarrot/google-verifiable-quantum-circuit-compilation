"""Price old-zero HMR debt against the global suffix span of individual physical wires."""
from retire2 import sites
from accum import *
N=12288;one=(1<<N)-1;tar={};masks={};features={};pending=[];qold=[-1]*43
todo={i for i,c in sites.items() if 9372<i<28000 and c>=.48 and not scope[i]}
def see(i,o,q,b,rec,m,full):
 if i in todo:
    tar[i]=q[o.qs[0]];pending.append(i)
 for j in pending[:]:
    if j<i:
        masks[j]=~b[ops[j].bs[0]]&one;pending.remove(j)
 if i<9373 or scope[i] or o.cond is not None:return
 for k,x in enumerate(q):
    if qold[k]!=x:
        # Store the latest occurrence: the last valid time is useful for more preceding HMR sites.
        features[x]=(i,k);qold[k]=x
scan.run(N,451279,see)
items=sorted(features.items(),key=lambda x:-x[1][0]);print(len(items),'features',flush=True);out=[]
for i in sorted(todo):
 ts=tar[i];m=masks[i];B=Basis();B.add(m,(i+1,-1))
 for x,co in items:
    if co[0]<=i:break
    B.add(x&m,co)
 sol=B.sol(ts&m)
 if sol is not None:
    hit=dict(i=i,g=sites[i],num=len(sol),solution=sol)
    print('HIT',i,sites[i],len(sol),sol[:10],flush=True);out.append(hit)
 else:print('screen',i,len(B.src),flush=True)
(H/'global_erase.json').write_text(json.dumps(out))
