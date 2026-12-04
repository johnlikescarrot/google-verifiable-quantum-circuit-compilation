import sys,itertools,collections,json
from map import HERE, D, TABLE
import numpy as np
sys.path.insert(0,str(HERE.parent/'root11_guard'))
from synth import decompose
from bank import Basis
def pack(z):return int.from_bytes(np.packbits(z,bitorder='little'),'little')
V=np.arange(4096);R=V*(V+1)//2;S=np.array(TABLE['seed_full'])//2
def vals(source,sz,offset=0):return {f'{source}{j}':pack(({'r':R,'d':D,'s':S,'v':V}[source]>>j)&1)for j in range(offset,sz)}
data={**vals('r',3),**vals('d',13,8),**vals('s',5),**vals('v',12)}
F=(1<<4096)-1
def quad(tab):
    b=Basis();b.add(F,())
    for k,v in tab.items():b.add(v,(k,))
    for a,c in itertools.combinations(tab,2):b.add(tab[a]&tab[c],(a,c))
    return b
def select(tags):return {k:data[k]for k in tags}
def nfmap(b):
    triples=[(j-1,r[0])for j,r in sorted(b.b.items(),reverse=True)]
    def func(x):
        for j,r in triples:
            if x>>j&1:x^=r
        return x
    return func
def fit(tags,Y):
    tab=select(tags);q=quad(tab);sol=q.sol(Y);results=[]
    if sol is not None:results.append((len(decompose(sol)['pairs']),[],decompose(sol)))
    else:
        rem=nfmap(q);T=rem(Y);ve=list(tab);xs=[0];n=len(ve)
        for k in ve:xs += [x^tab[k] for x in xs]
        opts=[a for a in range(1,len(xs)) if a.bit_count()<=2]+[a for a in range(1,len(xs)) if a.bit_count()==3 and len(ve)<=9]
        if len(opts)>80:opts=opts[:80]
        match={}
        for i,xx in enumerate(opts):
            for yy in opts[:i]:
                HH=xs[xx]&xs[yy]
                if HH in match:continue
                match[HH]=1
                # If the helper itself contributes, it already belongs in quadratic(tab).
                b=Basis()
                for ix,k in enumerate(ve):b.add(rem(HH&tab[k]),k)
                use=b.sol(T)
                if use is None:continue
                delta=Y
                for k in use:delta^=HH&tab[k]
                out=decompose(q.sol(delta)+[(u,'z')for u in use]);H=[[k for j,k in enumerate(ve)if xx>>j&1],[k for j,k in enumerate(ve)if yy>>j&1]]
                results.append((1+len(out['pairs']),H,out))
    return min(results,key=lambda rec:rec[0])if results else None
def run():
    for sense in (0,1):
        if sense==0:known=list(vals('r',3));goals=list(vals('s',4))
        else:known=['r2']+list(vals('s',4));goals=['r1','r0']
        tags=list(vals('d',13,8))+known
        for k in goals:
            sol=fit(tags,data[k]);print(sense,k,None if sol is None else (sol[0],sol[1],sol[2]),flush=True);tags.append(k)
if __name__=='__main__':run()
