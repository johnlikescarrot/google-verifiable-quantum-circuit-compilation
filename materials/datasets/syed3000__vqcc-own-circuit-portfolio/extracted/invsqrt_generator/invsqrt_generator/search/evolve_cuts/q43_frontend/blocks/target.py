from window_scan import HERE,OPS,ROOT,Packed,samples,Span
import sys,json
from functools import reduce
from operator import xor
from itertools import combinations
import numpy as np
KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src';sys.path[:0]=[str(KIT),str(KIT/'own')]
from loader_trace import addr
def extract():
    xs=samples(15632,5003);address=addr(xs);p=Packed(xs,5003)
    group=[int.from_bytes(np.packbits(address==j,bitorder='little').tobytes(),'little') for j in range(64)]
    reps=[(g&-g).bit_length()-1 for g in group]
    def truth(v):
        tab=0
        for j,r in enumerate(reps):
            if v>>r&1:v^=group[j];tab|=1<<j
        return v,tab
    groups=((28570,28585),(29560,29575,29583),(29560,29575),(29575,29583))
    rows={}
    for i,o in enumerate(OPS):
        for case in groups:
            if i==case[0]:
                target=o.qs[-1];chart=Span();piv={};pure=[]
                for j,v in enumerate(p.q):
                    if j==target:continue
                    u,t=truth(v);mask=1<<j
                    while u and u.bit_length() in piv:
                        x,tt,m=piv[u.bit_length()];u^=x;t^=tt;mask^=m
                    if u:piv[u.bit_length()]=u,t,mask
                    elif t and chart.labels_for(t) is None:
                        chart.add(t,mask);pure.append([hex(t),mask])
                rows[case]=dict(pure=pure,target=target,products=[])
            if i in case:
                a,b,_=o.qs
                rows[case]['products'].append([truth(p.q[w]) for w in (a,b)])
        p.step(o)
    result=[]
    for case,r in rows.items():
        if any(m for pair in r['products'] for m,t in pair):continue
        f=reduce(xor,(pair[0][1]&pair[1][1] for pair in r['products']))
        result.append(dict(rows=case,wire=r['target'],chart=r['pure'],products=[[hex(x[1]) for x in pair] for pair in r['products']],truth=hex(f)))
        print(case,'pure dimension',len(r['pure']),hex(f))
    (HERE/'targets.json').write_text(json.dumps(result,indent=1))
if __name__=='__main__':extract()
