# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Use one extra value coefficient to share four GF16 sites of a public nonzero Key query."""
from contextlib import contextmanager
from functools import lru_cache
import hashlib
from pathlib import Path

PARTIAL_PIN='48b7be0b2f1f88df3231f633bd5576ef06875504cd35bc90504ceec9367773fa'
WITNESSES={344:(5805016,(0,1,2,11),15998259,12175203,1439713,1)}
EXPECTED={344:12}
REPLACED_FUNCTIONS=('reopen_partial_repeated_key.tensor (nonzero public connections with a certified value lift)',)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def polynomial_value(coefficients,x,mul):
    v=0
    for c in reversed(coefficients):v=mul(v,x)^c
    return v

def relative_trace(x,orbit):
    out=0
    for _ in range(6):
        out^=x;x=orbit.E.pw(x,16,orbit.mul)
    return out

def output_weights(orb,g,points):
    B=orb.B
    mat=B.invmat([[B.power(p,i) for i in range(len(points))] for p in points])
    return [polynomial_value([orb.emb(row[j]) for row in mat],g,orb.mul) for j in range(len(points))]

def build_terms(partial,q,witness):
    orb=partial.Orbit;E=orb.E;B=orb.B;mul=orb.mul;iv=orb.U.inverse;bar=orb.U.conjugate
    g,chosen,u,C,A,b=witness
    alpha=1^partial.F.invert(q)
    assert alpha and u and C and A and b and len(set(chosen))==4
    poly=[1];v=g
    for _ in range(6):
        new=[0]*(len(poly)+1)
        for j,c in enumerate(poly):new[j]^=mul(c,v);new[j+1]^=c
        poly=new;v=E.pw(v,16,mul)
    sub={orb.emb(i):i for i in range(16)}
    assert set(poly)<=set(sub) and all(E.pw(g,16**j,mul)!=g for j in (1,2,3))
    der=polynomial_value([c if j%2 else 0 for j,c in enumerate(poly) if j],g,mul)
    square=lambda x:mul(x,x)
    ratio=mul(mul(mul(A,iv(b)),iv(alpha)),square(mul(der,iv(bar(der)))))
    assert mul(ratio,bar(ratio))==1
    sigma=1 if ratio==1 else 1^ratio
    aa=mul(mul(sigma,alpha),iv(square(der)))
    bb=mul(bar(sigma),iv(square(bar(der))))
    z=mul(bb,iv(b))
    assert aa==mul(z,A) and bb==mul(z,b)
    first_scale=mul(mul(u,z),der);lift_scale=mul(C,z)
    ordered=list(chosen)+[t for t in range(16) if t not in chosen]
    value_points=ordered[:12];derivative_points=ordered[:11]
    fw=output_weights(orb,g,value_points)
    sw=output_weights(orb,square(g),[B.m(t,t) for t in derivative_points])
    first_inv,second_inv=iv(first_scale),iv(sigma)
    ordinary=B.tensor16();corr=B.CORR
    terms=[];matched=[]
    for i,r in enumerate(value_points):
        pt=orb.emb(r);pval=polynomial_value(poly,pt,mul);x=g^pt
        drow=mul(pval,iv(mul(der,x)))
        vrow=mul(pval,mul(mul(u,z),iv(x))^lift_scale)
        srow=mul(square(pval),mul(aa,iv(square(x)))^mul(bb,iv(square(bar(x)))))
        def rows(coefficient):
            return E.colsrows([sub[relative_trace(mul(coefficient,1<<j),orb)] for j in range(24)],4)
        L,R=rows(vrow),rows(drow)
        # Squaring the right evaluation is binary-linear over the polynomial basis.
        R2=E.colsrows([B.m(E.apply(R,1<<j),E.apply(R,1<<j)) for j in range(24)],4)
        w0=mul(fw[i],first_inv)
        lift0=lambda e:mul(w0,orb.emb(e))
        if i<len(derivative_points):
            w1=mul(sw[i],second_inv)
            lift1=lambda e:mul(w1,orb.emb(e))<<24
            factor=mul(srow,iv(vrow)) if vrow else None
            if factor in sub and factor:
                small=sub[factor];matched.append(r)
                for a,t,w in corr:
                    terms.append((E.compose(a,L),E.compose(t,R),lift0(w&15)^lift1(B.m(small,w>>4))))
                continue
            S=rows(srow)
            for a,t,w in ordinary:terms.append((E.compose(a,S),E.compose(t,R2),lift1(w)))
        for a,t,w in ordinary:terms.append((E.compose(a,L),E.compose(t,R),lift0(w)))
    assert set(chosen)<=set(matched) and len(terms)==207-6*len(matched)
    assert all(a and b and w for a,b,w in terms)
    for i in range(24):
        h=1<<i
        for j in range(24):
            n=1<<j
            value=mul(h,n)|(mul(mul(alpha,h)^bar(h),square(n))<<24)
            assert E.value(terms,h,n)==value
    return tuple(terms)

def select_tensor(partial,q,witness):return build_terms(partial,q,witness)

@contextmanager
def install(key,expected_source_sha256):
    partial=key.P
    assert sha(__file__)==expected_source_sha256 and sha(partial.__file__)==PARTIAL_PIN
    original=partial.tensor;pair=partial.pair_query
    assert pair.__globals__['tensor'] is original and original.__module__==partial.__name__
    selected={q:select_tensor(partial,q,w) for q,w in WITNESSES.items()}
    counts={q:0 for q in selected};events=dict(calls=counts,terms={q:len(v) for q,v in selected.items()},status='RUNNING_P4T_QUERY')
    def choose(h):
        q=partial.F.invert(h) if h else None
        if q not in selected:return original(h)
        counts[q]+=1
        return selected[q]
    partial.tensor=choose
    try:
        yield events
        assert counts==EXPECTED and all(len(v)<186 for v in selected.values())
        events['status']='PASS_P4T_LIFTED_QUERY_TENSOR'
    finally:
        assert partial.tensor is choose and partial.pair_query is pair
        partial.tensor=original

