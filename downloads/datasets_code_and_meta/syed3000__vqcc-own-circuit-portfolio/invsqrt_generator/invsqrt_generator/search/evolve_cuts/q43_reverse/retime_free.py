"""Find clean ripple stages for exact retiming of all four phase-polynomial sectors."""
from accum import *
N=49152;Snaps={};late={}
class Slot:
 rows=sorted(i for i,o in ops.items() if 18020<=i<=20600 and o.name in ('CCX','CCZ','HMR') and not o.cond)

def v(i,o,q,b,rec,m,one):
 if i in Slot.rows:Snaps[i]=(q.copy(),m)
 if i in (20034,20061,20121,20171):late[i]=(q.copy(),m)
scan.run(N,812840,v);out={}
for rt,(p,m) in late.items():
    pins=([21,7,18,17]+([15,29,34] if rt==20171 else []) if rt in (20034,20171) else [21,17,7,18,16 if rt==20061 else 0,29]);res=[]
    for i,(q,active) in Snaps.items():
       if i>=rt or m&~active:continue
       B=Basis();B.add(m,-1);clean=[]
       for k,val in enumerate(q):
          x=B.sol(val&m)
          if x is not None:clean.append((k,x))
          B.add(val&m,k)
       if not clean:continue
       ip=[B.sol(p[k]&m) for k in pins]
       if any(v is None for v in ip):continue
       res.append(dict(row=i,clean=clean,pins=ip,orig=pins,scope=scope[i]))
    out[rt]=res;print(rt,'total',len(res),'best',sorted(res,key=lambda k:sum(len(q) for q in k['pins'])+min(len(z[1]) for z in k['clean']))[:1],flush=True)
(H/'retime_free.json').write_text(json.dumps(out))
