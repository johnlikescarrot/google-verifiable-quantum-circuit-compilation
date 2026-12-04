# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact two-shared-site GF24 tensor for eligible unequal quadratic places."""
from pathlib import Path
import json,itertools,random,hashlib,time
import reopen_correlated192 as B
import reopen_unequal_place_screen as U
E=B.E;G=B.G;m=B.m;mul=B.m24;emb=B.EMB

def base(generator,points):
    powers=[E.pw(generator,k,mul) for k in range(11)]
    coordinates=E.invbin([mul(powers[k],emb(1<<j)) for k in range(6) for j in range(4)])
    inverse=B.invmat([[B.power(p,k) for k in range(11)] for p in points])
    weights=[]
    for j in range(11):
        w=0
        for k in range(11):w^=mul(emb(inverse[k][j]),powers[k])
        weights.append(w)
    rows=[]
    for p in points:
        cols=[]
        for bit in range(24):
            v=E.apply(coordinates,1<<bit);out=0
            for k in range(6):out^=m((v>>(4*k))&15,B.power(p,k))
            cols.append(out)
        rows.append(E.colsrows(cols,4))
    return rows,weights

def build(v,r,s,shift=0):
    points=[r,s]+[p for p in range(16) if p not in (r,s)][:9]
    generator=4096^shift
    first,fw=base(generator,points)
    second,sw=base(mul(generator,generator),[m(p,p) for p in points])
    u=U.inverse(v)
    L=lambda H:(H>>12)^mul(u,H)
    lc=[L(1<<i) for i in range(24)];dc=[mul(1<<i,1<<i) for i in range(24)]
    sig=lambda rows,cols:sum(E.apply(rows,z)<<(4*j) for j,z in enumerate(cols))
    sigma=G.solve(sig(first[0],[1<<j for j in range(24)]),[sig(second[0],[mul(1<<i,z) for z in lc]) for i in range(24)])
    assert sigma
    hrows=E.colsrows([mul(sigma,z) for z in lc],24);drows=E.colsrows(dc,24)
    factors=[]
    for index in range(2):
        actual=sig(second[index],[mul(sigma,z) for z in lc])
        factor=next(c for c in range(1,16) if actual==sum(m(c,E.apply(first[index],1<<j))<<(4*j) for j in range(24)))
        factors.append(factor)
    for index in range(11):
        assert sig(second[index],dc)==sum(m(E.apply(first[index],1<<j),E.apply(first[index],1<<j))<<(4*j) for j in range(24))
    invsigma=U.inverse(sigma);terms=[];ordinary=B.tensor16()
    for index in range(2,11):
        for a,b,w in ordinary:
            terms.append((E.compose(a,first[index]),E.compose(b,first[index]),mul(fw[index],emb(w))))
            terms.append((E.compose(E.compose(a,second[index]),hrows),E.compose(E.compose(b,second[index]),drows),mul(invsigma,mul(sw[index],emb(w)))<<24))
    for index in range(2):
        for a,b,w in B.CORR:
            out=mul(fw[index],emb(w&15))|(mul(invsigma,mul(sw[index],emb(m(factors[index],w>>4))))<<24)
            terms.append((E.compose(a,first[index]),E.compose(b,first[index]),out))
    assert len(terms)==186
    return terms,dict(v=v,r=r,s=s,shift=shift,sigma=sigma,site_second_left_factors=factors,points=points),L

def main():
    start=time.monotonic();choices=[x for x in U.eligible() if x['irreducible']]
    checks=[];saved=None
    for choice in choices[::max(1,len(choices)//8)][:8]:
        terms,params,L=build(choice['v'],choice['r'],choice['s'])
        for i,j in itertools.product(range(24),repeat=2):
            H,D=1<<i,1<<j
            assert E.value(terms,H,D)==mul(H,D)|(mul(L(H),mul(D,D))<<24)
        rng=random.Random(20261113186+choice['v'])
        for _ in range(256):
            H,D=rng.randrange(1<<24),rng.randrange(1<<24)
            assert E.value(terms,H,D)==mul(H,D)|(mul(L(H),mul(D,D))<<24)
        checks.append(dict(**params,place_lambda=choice['lambda_i'],place_kappa=choice['kappa_i'],basis_checks=576,random_checks=256))
        if saved is None:saved=terms
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT186_TERM_UNEQUAL_PLACE_CORRELATED_TENSOR',output='low24=H*D; high24=(H_hi+H/v)*D^2',rank=186,cases=checks,terms=saved,tensor_sha256=hashlib.sha256(json.dumps(saved,separators=(',',':')).encode()).hexdigest(),seconds=time.monotonic()-start,limitations=['Stored tensor uses the first listed v; each other v requires build(v,r,s).','No full decoder or claim that all 17-place pairs qualify.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='terms'},indent=2))

if __name__=='__main__':main()
