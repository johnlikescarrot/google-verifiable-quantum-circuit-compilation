"""Reuse the existing 13-bit A/S interpolation, refit its table, then drop D0."""
from interpolate import *
def score(root,dd,ok):
    delta=dd-D[root];within=np.abs(delta)<=4;rr=ok[root,np.clip(delta,-4,4)+4].copy();rr[~within]=False
    return dict(no_seed=int((~rr[:,2]).sum()),best_constant=int(np.min(np.sum(~rr,axis=0))),
                oracle=int((~rr.any(axis=1)).sum()))
def fit13():
 ok=np.load(HERE/'interpolate_lattice.npz')['ok'];results=[]
 for g in range(64):
    root=np.arange(g*64,g*64+64);a0=int(A[g]);s0=int(B[g]);rr=[]
    for a,s in product(range(max(0,a0-9),min(8191,a0+9)+1),range(max(0,s0-10),min(127,s0+10)+1)):
      phase=coef(a,s,root,13);dd=(phase>>1)<<1
      r=score(root,dd,ok);r.update(a=a,s=s)
      rr.append(r)
    results.append({name:min(rr,key=lambda v:(v[name],v['no_seed'],abs(v['s']-s0),abs(v['a']-a0))) for name in ('no_seed','best_constant','oracle')})
 print([(m,sum(r[m][m] for r in results),sum(r[m][m]>0 for r in results)) for m in ('no_seed','best_constant','oracle')])
 (HERE/'floor13.json').write_text(json.dumps(results,indent=1))
if __name__=='__main__':fit13()
