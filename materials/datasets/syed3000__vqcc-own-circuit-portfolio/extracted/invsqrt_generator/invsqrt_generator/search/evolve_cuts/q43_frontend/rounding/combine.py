"""Screen fixed combinations of affine tie rules against all single-unit-critical inputs."""
from model import *
from itertools import product,combinations
def app():
 z=np.load(HERE/'critical.npz');x=np.union1d(z['xp'],z['xm']).astype(np.int64);v,h,k,d,se,m=inputs(x)
 xcut=list(np.array_split(np.arange(len(x)),16));safe={}
 for diff in range(-8,9):safe[diff]=truth(x,v,k,m+diff)[0]<1
 avail=np.array([safe[j] for j in range(-8,9)]);ids=np.arange(len(x))
 choices=[]
 for i in range(8):
    q,u,l,old=components(x,v,h,k,d,se,i);par=d>>8&1
    tests=[old,u,u^q^par^1,l,l^q^par^1,1-q,q,np.ones_like(q),np.zeros_like(q)]
    choices.append(np.array([(b-old)*(1-2*q) for b in tests],np.int8))
 families=[]
 for nn in (1,2,3):
    best=(len(x)+1,None)
    nm=1
    for idx in combinations(range(8),nn):
      for which in product(range(1,9),repeat=nn):
        out=np.zeros(len(x),np.int8)
        for i,opt in zip(idx,which):out+=choices[i][opt]
        misses=np.count_nonzero(~avail[out+8,ids]);nm+=1
        if misses<best[0]:best=misses,(idx,which)
    families.append(dict(ncuts=nn,best_misses=int(best[0]),best_config=best[1],count=nm-1));print(families[-1],flush=True)
 bests=[];total=0
 for rules in product(range(3),repeat=8):
    if not any(rules):continue
    out=sum(choices[i][opt] for i,opt in enumerate(rules) if opt)
    misses=int(np.count_nonzero(~avail[out+8,ids]));total+=1
    if not bests or misses<max(r['miss'] for r in bests):
        bests.append(dict(miss=misses,rules=rules));bests=sorted(bests,key=lambda z:z['miss'])[:15]
 print('ternary',bests[:3],flush=True)
 (HERE/'combinations.json').write_text(json.dumps(dict(cases=len(x),families=families,ternary_count=total,ternary_best=bests),indent=2))
if __name__=='__main__':app()
