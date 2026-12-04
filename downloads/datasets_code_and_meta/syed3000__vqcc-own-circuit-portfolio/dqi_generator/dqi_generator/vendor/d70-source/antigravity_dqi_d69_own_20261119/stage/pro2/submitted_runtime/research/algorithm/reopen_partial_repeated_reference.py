# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own complete classical reference for3+7 repeated pairs+16+0/infinity.

The finite early zero-pivot omission is an explicit admitted-domain condition.
This is not an official panel or a whole-circuit resource receipt.
"""
import json,random,time
from pathlib import Path
import two_endpoint_reference as K
import reopen_modular_options as Poly
from field_tensor import invert_field_matrix

F=K.F;A=K.ALG
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
GROUPS=[('single',i) for i in range(3)]+[('pair',i) for i in range(3,10)]+[('single',i) for i in range(10,26)]
SLOTS=[node for kind,node in GROUPS for _ in range(2 if kind=='pair' else 1)]
U=[0,0,1]
for node in SLOTS:U=A.product(U,[K.q_constant(node),1,1])
assert len(SLOTS)==33 and len(U)==69
QPAD=[K.q_constant(26),1,1]

def keval(p,node):
    v=(0,0)
    for c in reversed(p):v=K.kadd(K.kmul(v,(2*node,1)),(c,0))
    return v
def derivative(p):return [p[j+1] if not j%2 else 0 for j in range(len(p)-1)]
def geometry(syndromes):
    r=[0]*68
    for ell in range(68):
        for j in range(ell+1,69):r[ell]^=F.mul(U[j],syndromes[j-ell-1])
    dr=derivative(r);out=[]
    for kind,node in GROUPS:
        out.extend(keval(r,node))
        if kind=='pair':out.extend(keval(dr,node))
    out.extend(r[:2])
    for off in (0,1):
        value=0
        for j in range(69):value^=F.mul(U[j],syndromes[j+off])
        out.append(value)
    assert len(out)==70
    return out,r

def geometry_matrix():
    columns=[]
    for j in range(70):
        e=[0]*70;e[j]=1;columns.append(geometry(e)[0])
    return [[column[i] for column in columns] for i in range(70)]

def prefix_query(n,d,z,h,head,source,target):
    q=K.q_constant(source)^K.q_constant(target)
    assert q
    pv=(head[0]^F.mul(2*target,head[1]),head[1])
    if z is not None:
        coefficient=K.kadd((head[1],0),K.kscale(pv,h))
        z=K.kscale(K.kadd(z,K.kmul(coefficient,K.kmul(n,n))),q)
        h^=F.invert(q)
    return K.kadd(d,K.kmul(pv,n)),K.kscale(n,q),z,h

def finite(raw):
    heads=[];carry=(1,0);offset=0;events=[];pair_checks=[]
    for kind,node in GROUPS:
        rawu=tuple(raw[offset:offset+2]);offset+=2
        incoming=carry if len(heads)>=3 else (1,0)
        n=K.kmul(incoming,rawu);d=incoming;z=None;h=0
        if kind=='pair':
            rawv=tuple(raw[offset:offset+2]);offset+=2
            for source in SLOTS[:len(heads)]:h^=F.invert(K.q_constant(source)^K.q_constant(node))
            z=K.kmul(K.kmul(incoming,incoming),K.kadd(rawv,K.kscale(rawu,h)))
        for j,head in enumerate(heads):n,d,z,h=prefix_query(n,d,z,h,head,SLOTS[j],node)
        if kind=='pair':
            assert not h
            if n==(0,0):return None,dict(kind='early_pair_first_zero',slot=len(heads))
            ni=K.kinv(n);h0=K.kmul(d,ni)
            second=K.kadd(K.kmul(z,K.kmul(ni,ni)),(h0[1],0))
            if second==(0,0):return None,dict(kind='early_pair_second_zero',slot=len(heads)+1)
            h1=K.kinv(second)
            first=[h0[0]^F.mul(2*node,h0[1]),h0[1]]
            following=[h1[0]^F.mul(2*node,h1[1]),h1[1]]
            pair_checks.append(dict(slot=len(heads),node=node,carry_in=incoming,carry_out=n))
            heads.extend((first,following));carry=n
        else:
            zero=n==(0,0)
            if zero:
                events.append(len(heads))
                if len(heads)<17:return None,dict(kind='early_single_zero',slot=len(heads))
                n,d=d,n
            assert n!=(0,0)
            h0=K.kmul(d,K.kinv(n));heads.append([h0[0]^F.mul(2*node,h0[1]),h0[1]])
            carry=n if len(heads)>3 else (1,0)
    assert offset==66
    return (heads,carry,events,pair_checks),None

def endpoints(raw,heads,carry):
    ca,cb=carry
    flag=int(ca==0)^int(cb==0)
    if flag:ca^=cb;cb^=F.mul(2,ca)
    assert ca and cb
    triples=[]
    for endpoint,scale in enumerate((ca,cb)):
        h=0
        for node in SLOTS:h^=F.invert(K.q_constant(node)) if endpoint==0 else 1
        u,v=raw[66+2*endpoint:68+2*endpoint]
        triple=(F.mul(scale,u),scale,F.mul(F.mul(scale,scale),v^F.mul(h,u)))
        for head,node in zip(heads,SLOTS):
            pv=head if endpoint==0 else head[::-1]
            triple,h=K.query(triple,pv,K.q_constant(node) if endpoint==0 else 1,1,h)
        assert h==0;triples.append(triple)
    pair=K.endpoint_pair(triples,tuple(QPAD))
    n,d=A.trim(pair['N'][:]),A.trim(pair['D'][:]);unit_checks=0
    for j in reversed(range(33)):
        if keval(d,SLOTS[j])==(0,0):
            assert j>=17 and heads[j]==[0,0],('fold_unit',j,heads[j])
        else:unit_checks+=1
        n,d=d,A.add(A.product(heads[j],d),A.product([K.q_constant(SLOTS[j]),1,1],n))
    return n,d,pair,unit_checks

def main():
    started=time.monotonic();rng=random.Random(2026111410)
    matrix=geometry_matrix();inverse=invert_field_matrix(matrix,F)
    for _ in range(4):
        data=[rng.randrange(4096) for _ in range(70)];got,_=geometry(data)
        restored=[]
        for row in inverse:
            value=0
            for c,x in zip(row,got):value^=F.mul(c,x)
            restored.append(value)
        assert restored==data
    accepted=[];rejected=[];fold_checks=0
    for w in range(36):
        for trial in range(8):
            errors=[(x,rng.randrange(1,4096)) for x in rng.sample(range(1,4096),w)]
            raw,_=geometry(K.syndromes(errors));rec,failure=finite(raw)
            if failure is not None:
                rejected.append(dict(weight=w,**failure));continue
            heads,carry,zeros,pair_checks=rec
            n,d,pair,checks=endpoints(raw,heads,carry);fold_checks+=checks
            assert len(d)==36,(w,len(d))
            assert Poly.gcd(d,derivative(d))==[1],('squarefree',w)
            for x,e in errors:
                assert A.evaluate_polynomial(d,x)==0
                slope=A.jet(d,x)[1];assert slope
                value=F.mul(A.evaluate_polynomial(n,x),F.invert(slope))
                assert value==F.mul(F.mul(e,x),A.evaluate_polynomial(U,x)),('residue',w,x)
            # Every extra factor is nonphysical except the allowed zero node.
            for x in (0,1,2,7,31,101,4095):
                if x and all(x!=a for a,e in errors):assert A.evaluate_polynomial(d,x)!=0
            accepted.append(dict(weight=w,late_zero_slots=zeros,endpoint_order=pair['order'],endpoint_pad=pair['pad']))
    assert all(any(row['weight']==w for row in accepted) for w in range(17,36))
    targets=json.loads((Path(__file__).resolve().parents[1]/'arithmetic/reopen_orbit186_singles.json').read_text())['targets']
    singleton_queries=[]
    for node in range(3,10):
        qs=[K.q_constant(node)^K.q_constant(j) for j in range(3)];h=0
        for q in qs:h^=F.invert(q)
        row=[]
        for q in qs:
            assert h;effective=F.invert(h);assert effective in targets;row.append(effective);h^=F.invert(q)
        assert not h;singleton_queries.append(dict(node=node,effective_q=row))
    result=dict(notice=NOTICE,status='PASS_MIXED_HERMITE_GEOMETRY_AND_ADMITTED_FULL_POLYNOMIAL_REFERENCE',
        layout=GROUPS,finite_slots=SLOTS,modulus_U=U,fresh_padding_q=QPAD,
        geometry_rank=70,inverse_random_checks=4,
        accepted_cases=len(accepted),intentional_early_zero_rejections=len(rejected),
        actual_fold_unit_checks=fold_checks,accepted=accepted,rejected=rejected,
        query_census=dict(repeated_group_pairs=21,paired_T_saving_per_pair=74,
            repeated_group_cross_saving_T=1554,singleton_prefix_queries=21,
            paired_T_saving_per_singleton=24,singleton_prefix_saving_T=504,
            total_query_saving_T=2058,singleton_maps=singleton_queries),
        local_ABI='A repeated group consumes raw(u,v) plus incoming unit lambda. After prior queries it maps(N,D,Z) to carryN, H0=D/N, H1=1/(Z/N²+H0_hi), with first and second pivots required nonzero. The next group is encoded using that retained N, not the old hypothetical second normalizer carry.',
        first_boundary='The unchanged first3-special map leaves carry1 before group3; incoming u,v scaling is free. After its three prior-head queries, local D is quantum and the generic1411 core still applies.',
        last_boundary='After pair ending atslot16, the outgoing carry feeds ordinary singleton slot17. Only one rawGF24 input is encoded at that seam; exact matched census is owned by Arithmetic.',
        synthesis_unit_proof='An early zero Dchild(alpha) would make both reconstructed parent polynomials divisible by that irreducible q. The common factor persists through all outer matrices. Final locator consists of physical linear factors and later padding q distinct from all early repeated q, so the admitted early fold cannot have this zero.',
        limitations=['Classical value algebra and exact tensor call census only; no full native key or measured whole peak yet.',
            'Rare early finite zero pivots are intentional failures, consistent with the inherited cutoff policy. These288 diagnostic cases do not estimate their rare probability.',
            'The final pair-to-single carry/HMR interface and updated local total are still being measured.',
            'The weight-dependent amplitude masks must use this updated U; existing masks are not reused unchanged.'],seconds=time.monotonic()-started)
    Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('accepted','rejected','modulus_U')},indent=2))

if __name__=='__main__':main()
