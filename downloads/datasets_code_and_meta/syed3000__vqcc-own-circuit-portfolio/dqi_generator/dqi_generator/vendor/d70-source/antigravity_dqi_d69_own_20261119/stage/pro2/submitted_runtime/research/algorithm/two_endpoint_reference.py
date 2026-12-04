# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own mixed 33-quadratic/0/infinity geometry and exact endpoint reference.

Classical algebra only. No native circuit or resource acceptance claim.
Run: /usr/bin/python3.13 -B research/algorithm/two_endpoint_reference.py
"""
from pathlib import Path
import json
import random
import sys

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'research/common/dqi_source/src'
sys.path[:0]=[str(SRC/'pro1_controller_bundle/1_task/official'),
 str(SRC/'controller_work/work/round2/milestone152/source')]
from confluent_reference import Algebra
from field_tensor import invert_field_matrix

ALG=Algebra(12); F=ALG.field; DELTA=2048
NOTICE=Path(__file__).read_text().splitlines()[0][2:]

def kadd(a,b):return (a[0]^b[0],a[1]^b[1])
def kmul(a,b):
    ac=F.mul(a[0],b[0]);bd=F.mul(a[1],b[1])
    return (ac^F.mul(DELTA,bd),F.mul(a[0],b[1])^F.mul(a[1],b[0])^bd)
def kscale(a,c):return (F.mul(a[0],c),F.mul(a[1],c))
def kinv(a):
    norm=F.mul(a[0],a[0])^F.mul(a[0],a[1])^F.mul(DELTA,F.mul(a[1],a[1]))
    assert norm
    return kscale((a[0]^a[1],a[1]),F.invert(norm))
def q_constant(i):
    t=2*i;return DELTA^F.mul(t,t)^t
def modulus():
    U=[0,0,1]
    for i in range(33):U=ALG.product(U,[q_constant(i),1,1])
    assert len(U)==69
    return U
U=modulus()

def syndromes(errors):
    S=[0]*70
    for a,e in errors:
        power=a
        for j in range(70):
            S[j]^=F.mul(e,power);power=F.mul(power,a)
    return S
def geometry(S):
    assert len(S)==70
    R=[0]*68
    for ell in range(68):
        for k in range(ell+1,69):R[ell]^=F.mul(U[k],S[k-ell-1])
    out=[]
    for i in range(33):
        value=(0,0)
        for c in reversed(R):value=kadd(kmul(value,(2*i,1)),(c,0))
        out.extend(value)
    out.extend(R[:2])
    for offset in (0,1):
        value=0
        for k in range(69):value^=F.mul(U[k],S[k+offset])
        out.append(value)
    return out,R
def geometry_matrix():
    columns=[]
    for j in range(70):
        basis=[0]*70;basis[j]=1;columns.append(geometry(basis)[0])
    return [[columns[j][i] for j in range(70)] for i in range(70)]

def finite_heads(raw):
    heads=[];zero_selections=[]
    for i in range(33):
        n=tuple(raw[2*i:2*i+2]);d=(1,0)
        for j,(a,b) in enumerate(heads):
            p=(a^F.mul(2*i,b),b)
            n,d=kscale(kadd(d,kmul(p,n)),F.invert(q_constant(i)^q_constant(j))),n
        zero=n==(0,0)
        if zero:n,d=d,n
        assert n!=(0,0)
        a,b=kmul(d,kinv(n));heads.append((a^F.mul(2*i,b),b))
        zero_selections.append(zero)
    return heads,zero_selections

def connection_start(endpoint):
    h=0
    for j in range(33):h^=F.invert(q_constant(j)) if endpoint==0 else 1
    return h
def query(triple,p,q,qd,h):
    n,d,w=triple;pv,pd=p
    w=F.mul(q,w^F.mul(pd^F.mul(h,pv),F.mul(n,n)))
    return (d^F.mul(pv,n),F.mul(q,n),w),h^F.mul(qd,F.invert(q))
def endpoint_triples(raw,heads,carriers):
    result=[]
    for endpoint in (0,1):
        value,slope=raw[66+2*endpoint:68+2*endpoint]
        scale=carriers[endpoint];assert scale
        h=connection_start(endpoint)
        triple=(F.mul(scale,value),scale,F.mul(F.mul(scale,scale),slope^F.mul(h,value)))
        for j,(a,b) in enumerate(heads):
            p=(a,b) if endpoint==0 else (b,a)
            q=q_constant(j) if endpoint==0 else 1
            triple,h=query(triple,p,q,1,h)
        assert h==0
        result.append(triple)
    return result
def normalize(triple):
    n,d,w=triple;assert n
    inv=F.invert(n)
    return (F.mul(d,inv),F.mul(w,F.mul(inv,inv))),n

def endpoint_pair(triples,qpad=None):
    """Two ordered heads, fixed-degree seed/padding, and chart erasure predicate."""
    if qpad is None:qpad=(q_constant(33),1,1)
    t0,t1=triples;c=int(t0[0]==0)
    if c:t0,t1=t1,t0
    f0=int(t0[0]==0)
    if f0:t0=(t0[1],t0[0],t0[2])
    first,carry0=normalize(t0)
    t1,h=query(t1,(first[1],first[0]),1,0,0);assert h==0
    f1=int(t1[0]==0)
    if f1:t1=(t1[1],t1[0],t1[2])
    second,carry1=normalize(t1)
    a,b=first;cc,d=second
    if f1:
        assert second==(0,0),('nonterminal_second_zero',triples,first,second)
        childN=[0];childD=[0,carry1]
    else:
        childN=[carry1];childD=[F.mul(carry1,d),F.mul(carry1,cc)]
    childD=ALG.trim(childD)
    pad=int(childD==[0])
    if pad:assert first==(0,0),('nonterminal_zero_denominator',triples,first,second)
    N=childD
    D=ALG.add(ALG.product([a,b],childD),ALG.product(list(qpad) if pad else [0,0,1],childN))
    N=N+[0]*(2-len(N));D=D+[0]*(3-len(D))
    if c:N.reverse();D.reverse()
    recovered_c=int(N[0]==0 and D[0]!=0)
    assert recovered_c==c,('chart_predicate',triples,first,second,N,D,c)
    return dict(N=N,D=D,first=first,second=second,carriers=[carry0,carry1],
                order=c,first_zero=f0,last_zero=f1,pad=pad)

def outer_synthesis(pair,heads):
    N,D=ALG.trim(pair['N'][:]),ALG.trim(pair['D'][:])
    for i in reversed(range(33)):
        N,D=D,ALG.add(ALG.product(list(heads[i]),D),ALG.product([q_constant(i),1,1],N))
    return N,D

def audit():
    rng=random.Random(2026111340)
    matrix=geometry_matrix();inverse=invert_field_matrix(matrix,F)
    for _ in range(3):
        data=[rng.randrange(4096) for _ in range(70)];transformed=geometry(data)[0]
        recovered=[]
        for row in inverse:
            value=0
            for a,b in zip(row,transformed):value^=F.mul(a,b)
            recovered.append(value)
        assert recovered==data
    cases=[];count=0
    # Full-pipeline algebra over actual error patterns, deliberately including all weights.
    for weight in range(36):
        for trial in range(4):
            errors=[(a,rng.randrange(1,4096)) for a in rng.sample(range(1,4096),weight)]
            raw,R=geometry(syndromes(errors));heads,zeros=finite_heads(raw)
            carriers=[rng.randrange(1,4096),rng.randrange(1,4096)]
            triples=endpoint_triples(raw,heads,carriers)
            pair=endpoint_pair(triples);N,D=outer_synthesis(pair,heads)
            assert len(D)==36,('degree',weight,pair,len(D))
            for root,amp in errors:
                assert ALG.evaluate_polynomial(D,root)==0
                derivative=ALG.jet(D,root)[1];assert derivative
                value=F.mul(ALG.evaluate_polynomial(N,root),F.invert(derivative))
                expected=F.mul(F.mul(amp,root),ALG.evaluate_polynomial(U,root))
                assert value==expected,('residue',weight,root,value,expected,pair)
            assert ALG.evaluate_polynomial(D,0)!=0 or ALG.jet(D,0)[1]!=0
            count+=1
            cases.append(dict(weight=weight,order=pair['order'],first_zero=pair['first_zero'],
                 last_zero=pair['last_zero'],pad=pair['pad']))
    return dict(copyright=NOTICE,status='PASS_CLASSICAL_MIXED_GEOMETRY_AND_ENDPOINTS',
        geometry_rank=70,geometry_inverse_random_checks=3,actual_error_cases=count,
        cases=cases,limitations=['No quantum circuit, value/phase proof, or full resource model.',
        'Four samples per weight are algebra diagnostics, not an official-board failure estimate.',
        'Finite-stage exceptional gaps are not exhaustively covered.'])

if __name__=='__main__':
    result=audit();Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
