"""Search post-measurement Pauli phases on existing arithmetic to erase expensive branch coins."""
from bank import *
from collections import Counter,defaultdict
R={};ops={r:o for r,line in enumerate(scan.SRC.read_text().splitlines(),1) if (o:=scan.parse_line(line))}
# Reuse measured branch-sensitivity ordering by matching the corresponding static HMR instance.
old=[(r,o) for r,s in enumerate((ROOT/'fusion3_reduced_anchor/reproduced/F16plus/results/invsqrt_f16_plus_v1.kmx').read_text().splitlines(),1) if (o:=scan.parse_line(s)) and o.name=='HMR']
new=[(r,o) for r,o in ops.items() if o.name=='HMR']
assert len(old)==len(new)
trans={r:k for (r,a),(k,b) in zip(old,new) if a.line==b.line}
sites={trans[r]:v for v,choice,r,l,k in json.loads((H.parent/'influences.json').read_text()) if choice==0 and r in trans and r>9300 and v>=.48}
def record(N,seed,mask=0):
 states={};targets={}
 def visit(r,o,q,b,recent,act,one):
    if r<min(sites):return
    if r in sites:targets[r]=q[o.qs[0]]
    if o.name in ('CCX','CCZ','CSWAP','HMR') and act==one:
        states[r]=q.copy()
 scan.run(N,seed,visit);return states,targets
def run(N,seed,distance):
 st,tar=record(N,seed);one=(1<<N)-1
 hits={};rows=sorted(st)
 for i,cy in sorted(sites.items(), key=lambda p:(-p[1],p[0])):
    if i not in st:continue
    b=Basis();b.add(one,(i+1,'NEG'))
    for r in (j for j in rows if j>i and j<=i+distance):
       q=st[r];o=ops[r]
       if len(b.src)==1:
           ar=range(43)
       elif o.name=='HMR':
           ar=o.qs
       elif o.name=='CCZ':continue
       else:ar=[o.qs[-1]] if o.name=='CCX' else list(o.qs[1:])
       for a in ar:
           b.add(q[a],(r,'Z',a))
           for j in range(43):
               if j!=a:b.add(q[a]&q[j],(r,'CZ',a,j))
       sol=b.sol(tar[i])
       if sol is not None:
           hits[i]=sol;print('hit',i,r,cy,len(sol),flush=True);break
       if len(b.src)>N//3:break
 (H/'retire2hits.json').write_text(json.dumps(hits))
if __name__=='__main__':run(*map(int,sys.argv[1:]))
