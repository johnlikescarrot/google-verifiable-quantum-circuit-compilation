# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact two-site eligibility for unequal-linear-term quadratic places."""
from pathlib import Path
from collections import Counter
import json,time,random
import reopen_correlated192 as B
K=B.K;mul=B.m24;emb=B.EMB

def conjugate(x):return x^(x>>12)
def inverse(x):
    a,b=x&4095,x>>12
    z=K.invert(K.mul(a,a)^K.mul(a,b)^K.mul(2048,K.mul(b,b)))
    return K.mul(a^b,z)|(K.mul(b,z)<<12)
def trace(x):
    result=0
    for _ in range(12):result^=x;x=K.mul(x,x)
    assert result in (0,1)
    return result

def eligible():
    rows=[]
    for r in range(16):
        x=4096^emb(r)
        for t in range(1,16):
            y=x^emb(t)
            for c in range(1,16):
                C=emb(c)
                numerator=mul(mul(x^mul(C,y),x^1),y^1)
                denominator=mul(x,y^1)^mul(C,mul(y,x^1))
                if not denominator:continue
                v=conjugate(mul(numerator,inverse(denominator)))
                ell=1^(v>>12)
                if not ell:continue
                lam=K.invert(ell);kap=2048^K.mul(lam,v&4095)
                rows.append(dict(r=r,s=r^t,c=c,v=v,lambda_i=lam,kappa_i=kap,irreducible=bool(trace(K.mul(kap,K.mul(ell,ell))))))
    return rows

def main():
    start=time.monotonic();rows=eligible();good=[row for row in rows if row['irreducible']]
    lookup={row['v']:row for row in good};places=sorted({(row['lambda_i'],row['kappa_i']) for row in good})
    assert len(rows)==3600 and len(good)==1968 and len(places)==984
    equal=[row for row in rows if row['v']<4096]
    assert len(equal)==16 and all(row['r']^row['s']==1 and row['c']==1 and trace(row['v'])==1 and not row['irreducible'] for row in equal)
    roots={K.mul(x,x)^x:x for x in range(4096)}
    places=[(1,2048)]+places
    data=[]
    for a,k in places:
        ia=K.invert(a);b=K.mul(a,roots[K.mul(k,K.mul(ia,ia))^2048])
        data.append((a,k,b,ia))
    adjacency=[0]*len(data);directed=0;reciprocal=0
    for i,(a,k,b,ia) in enumerate(data):
        for j,(aa,kk,bb,iaa) in enumerate(data):
            if i==j:continue
            hi=1^K.mul(aa,ia)
            lo=K.mul(K.mul(2048,K.mul(aa,aa))^K.mul(bb,bb)^K.mul(a,bb)^k,K.mul(ia,iaa))
            if lo|(hi<<12) in lookup:adjacency[i]|=1<<j;directed+=1
    for i,adj in enumerate(adjacency):
        reciprocal+=sum(bool(adjacency[j]>>i&1) for j in range(i) if adj>>j&1)
    # Greedy clique screens over every deterministic starting vertex. This is
    # a lower-bound construction, not a maximum-clique proof.
    best=[]
    undirected=[sum((bool(adjacency[j]>>i&1) and bool(adjacency[i]>>j&1))<<j for j in range(len(data))) for i in range(len(data))]
    for seed in range(len(data)):
        clique=[seed];candidates=undirected[seed]
        while candidates:
            ids=[];v=candidates
            while v:b=v&-v;ids.append(b.bit_length()-1);v^=b
            chosen=max(ids,key=lambda j:(undirected[j]&candidates).bit_count())
            clique.append(chosen);candidates&=undirected[chosen]
        if len(clique)>len(best):best=clique
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT_UNEQUAL_PLACE_TWO_SITE_ELIGIBILITY',reference_place=[1,2048],total_choices=len(rows),irreducible_choices=len(good),distinct_eligible_places=len(places)-1,equal_lambda_choices=equal,example=good[0],graph_vertices=len(data),directed_edges=directed,reciprocal_edges=reciprocal,greedy_reciprocal_clique_size=len(best),greedy_clique=[dict(index=i,lambda_i=data[i][0],kappa_i=data[i][1],root_shift=data[i][2]) for i in best],two_site_rank=186,old_one_site_rank=192,max_17_group_saving=1632,seconds=time.monotonic()-start,limitations=['Two-site eligibility is for the Frobenius-adapted genus-zero GF16 interpolation family.','The greedy clique is a construction, not a maximum-clique proof.','No whole decoder or failure law is claimed.'],eligible_rows=good)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='eligible_rows'},indent=2))

if __name__=='__main__':main()
