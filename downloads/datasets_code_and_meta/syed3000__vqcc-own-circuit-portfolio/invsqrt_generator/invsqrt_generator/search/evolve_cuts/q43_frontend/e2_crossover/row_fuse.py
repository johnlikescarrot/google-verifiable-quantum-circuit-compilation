"""Exact algebraic cost screen for fused bounded interpolation rows of F16+."""
from peek import HERE,C
import sys,json,numpy as np
sys.path.insert(0,str(HERE.parent/'root11_loader'))
from transport import FULL,ADDR,columns,linear,search
from itertools import combinations
R=HERE.parents[2];A,S=(np.asarray(json.loads((R/'fusion3_reduced_anchor/kit_release/F16plus/frozen_source/fusion64/numeric/lattice_d13_half38sel.json').read_text())[k],np.int64)for k in ('A','S'))
def table(start,size):
    ss=S[:,None];r=np.arange(1<<size)[None,:];dlt=np.zeros((64,1<<size),dtype=np.int64)
    for j in range(size):
        sp=5-start-j;sg=r>>j&1
        mag=(ss>>(sp+1))+((ss>>sp)&1)*(1-sg)+((((ss>>(sp-1))&1)*sg)if sp else 0)
        dlt+=(1-2*sg)*mag
    return (dlt*(1-2*(r>>(size-1)))).astype(int)
def target_chart(t,src):
    base=C(src);y=C(src);z=C();allrows=[]
    for j in range(int(t.max()).bit_length()):
        coeff=t>>j&1
        for v in range(int(np.log2(t.shape[1]))):
            for k in range(t.shape[1]):
                if k>>v&1:coeff[:,k]^=coeff[:,k^(1<<v)]
        xx=[columns(a,1)[0]for a in coeff.T]
        for g in xx:y.add(g)
        for g in xx[1:]:z.add(g)
        allrows.append(xx)
    return allrows,{'new_address_directions':len(y.g)-len(base.g),'variable_term_address_rank':len(z.g),'nonzero_variable_terms':sum(g!=0 for row in allrows for g in row[1:]),'nontrivial_terms':sum(g not in (0,FULL)for row in allrows for g in row[1:])}
def run():
    rr=[]
    for start,size in [(0,2),(0,3),(0,4),(1,2),(1,3),(2,2),(2,3),(3,2),(4,2)]:
        tab=table(start,size);src=[FULL]+ADDR+columns(A,13)+columns(S,7)
        xx,out=target_chart(tab,src);out.update(start=start,size=size,mag=int(tab.max()),zero_min=int(tab.min()));rr.append(out);print(out,flush=True)
    (HERE/'fused_row_budget.json').write_text(json.dumps(rr,indent=1)+'\n')
if __name__=='__main__':run()
