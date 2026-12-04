"""Fit free affine operations only on trajectories on which a paid arithmetic update matters."""
from approx import *
from itertools import combinations
from functools import reduce
from operator import xor
from random import Random
from fractions import Fraction
sys.path.insert(0,str(HERE.parents[1]))
from transport import Span
def pack(x,ns):return np.unpackbits(np.frombuffer(x.to_bytes((ns+7)//8,'little'),np.uint8),bitorder='little')[:ns]
def generate_cols(name,wires,q,small):
    if name=='CCZ':
        out=[((),small)]
        out.extend(((i,),q[i])for i in range(43));out.extend(((i,j),q[i]&q[j])for i,j in combinations(range(43),2))
        return out,reduce(lambda a,i:a&q[i],wires,small)
    a,b,c=wires
    if name=='CCX':return [((),small)]+[((i,),q[i])for i in range(43)if i!=c], q[a]&q[b]
    return [((),small),((b,c),q[b]^q[c])]+[((i,),q[i])for i in range(43)if i not in (b,c)],q[a]&(q[b]^q[c])
def transform(n,seed,prior=None):
    xs,sm,prog,ff=prepare(n,seed,prior=prior)
    if prior is None:rows=[row for row in ff if OPS[row].name in ('CCX','CSWAP')] # CCZ phase always observable
    else:rows=list(prior)
    result={}
    ops={row:(op,w,g)for row,op,w,g,_ in prog}
    for i in range(0,len(rows),max(4,min(32,(1<<16)//n))):
        group=rows[i:i+max(4,min(32,(1<<16)//n))]
        observed={};f=raw(xs,sm,prog,[[r]for r in group],per_shot=True,toggle=True,probes=observed)
        for row,need in zip(group,f):
            if row not in observed or row not in ops:continue
            op,w,g=ops[row];q=observed[row];need&=g
            cols,target=generate_cols(op,w,q,sm)
            if prior is not None:
                terms=prior[row]['terms'];keys={k:z for k,z in cols}
                diff=target^reduce(xor,(keys[tuple(k)]for k in terms),0)
                if not diff&need:result[row]=prior[row]
                continue
            span=Span()
            for key,col in cols:span.add(col&need,key)
            sol=span.labels_for(target&need)
            if sol is not None:
                result[row]=dict(op=op,wires=w,terms=sol,active=g.bit_count(),care=need.bit_count())
    print(n,'gates',len(rows),'approximations',len(result),'rows',list(result)[:30],flush=True);return result
def main():
    r=transform(1536,781233)
    if r:r=transform(4096,911751,r)
    if r:r=transform(24576,121833,r)
    (HERE/'affine_care.json').write_text(json.dumps(r,indent=1))
if __name__=='__main__':main()
