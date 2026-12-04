# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own full-weight-range Sylvester kernel retention and component budget.

This retains the35-w kernel coordinates in existing physical data capacity;
it does not project, measure or erase them. The weight-dependent addressing
and the central consuming modular multiplication are not implemented here.
"""
from functools import cache
import json
from pathlib import Path
import random
import two_endpoint_reference as K

F=K.F
NOTICE=Path(__file__).read_text().splitlines()[0][2:]

def add(a,b):
    c=[0]*max(len(a),len(b))
    for i,x in enumerate(a):c[i]^=x
    for i,x in enumerate(b):c[i]^=x
    return c
def product(a,b):
    if not a or not b:return []
    c=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]^=F.mul(x,y)
    return c
def monicdiv(a,b):
    assert b and b[-1]==1
    r=a[:];d=len(b)-1;q=[0]*max(0,len(a)-d)
    for i in reversed(range(len(q))):
        q[i]=r[i+d]
        for j,c in enumerate(b):r[i+j]^=F.mul(q[i],c)
    assert not any(r[d:]);return q,r[:d]
def squarepoly(a):
    c=[0]*max(0,2*len(a)-1)
    for i,x in enumerate(a):c[2*i]=F.mul(x,x)
    return c
def trim(a,n):return (a+[0]*n)[:n]

@cache
def triangular_count(length,band):
    if length<=1 or band==0:return 0
    m=length//2;k=length-m
    cross=sum(1 for j in range(k) for i in range(m) if m+j-i<=band)
    return triangular_count(m,band)+triangular_count(k,band)+min(length-1,cross)

def budget(w):
    k=35-w;d=w//2;other_length=(w+1)//2
    # For odd w, monic F degree(w-1)/2; for even w, monic E degreew/2.
    quotient_division=triangular_count(k,d)
    low_remainder=0 if not d or not k else d+min(d,k)-1
    kernel_shear=0 if not other_length or not k else other_length+k-1
    canonical=quotient_division+low_remainder+kernel_shear
    remaining_length=35-d
    embedding=(2*d-1 if d else 0)+triangular_count(remaining_length,d)
    return dict(weight=w,kernel_fields=k,monic_factor_degree=d,
        quotient_division_products=quotient_division,low_remainder_products=low_remainder,
        kernel_shear_products=kernel_shear,canonical_paired_T=canonical*84,
        final_embedding_paired_T=embedding*84,combined_paired_T=(canonical+embedding)*84,
        central_modular_dimension=d,total_quantum_data_fields=35+k+w)

def main():
    rng=random.Random(2026111385);cases=0;rows=[]
    for w in range(36):
        for _ in range(16):
            # D is monic and squarefree on the actual physical root alphabet.
            D=[1]
            for a in rng.sample(range(1,4096),w):D=product(D,[a,1])
            E=[F.pow(x,1<<11) for x in D[::2]]
            FF=[F.pow(x,1<<11) for x in D[1::2]]
            c=[rng.randrange(4096) for _ in range(70-w)]
            A=[F.pow(x,1<<11) for x in c[::2]];B=[F.pow(x,1<<11) for x in c[1::2]]
            expected=trim(add(product(A,FF),product(B,E)),35)
            if w&1:
                T,R=monicdiv(B,FF);X=add(A,product(E,T));monic,other=FF,E
                assert trim(add(R,product(FF,T)),len(B))==B
                assert trim(add(X,product(E,T)),len(A))==A
            else:
                T,R=monicdiv(A,E);X=add(B,product(FF,T));monic,other=E,FF
                assert trim(add(R,product(E,T)),len(A))==A
                assert trim(add(X,product(FF,T)),len(B))==B
            assert len(T)==35-w and len(R)==w//2
            assert len(X)+len(R)==35
            assert trim(add(product(X,monic),product(R,other)),35)==expected
            # The retained T is exactly the square-column kernel coordinate.
            canonical=add(squarepoly(X),[0]+squarepoly(R)) if w&1 else add(squarepoly(R),[0]+squarepoly(X))
            reconstructed=add(canonical,product(D,squarepoly(T)))
            assert trim(reconstructed,len(c))==c
            cases+=1
        rows.append(budget(w))
    weights=json.loads((Path(__file__).resolve().parents[1]/'space/split_stash_capacity.json').read_text())['weight_probabilities']
    result=dict(notice=NOTICE,status='PASS_ALL_WEIGHT_TERMINAL_KERNEL_RETENTION_ALGEBRA',
        exact_cases=cases,weights_checked=list(range(36)),rows=rows,
        expected_components_paired_T=sum(p*r['combined_paired_T'] for p,r in zip(weights,rows)),
        expected_canonical_paired_T=sum(p*r['canonical_paired_T'] for p,r in zip(weights,rows)),
        expected_embedding_paired_T=sum(p*r['final_embedding_paired_T'] for p,r in zip(weights,rows)),
        odd_weight='D=E²+xF², F monic; divide B=F*T+R; X=A+E*T; H=X*F+R*E.',
        even_weight='E monic; divide A=E*T+R; X=B+F*T; H=X*E+R*F.',
        physical_capacity='Preserved monic D usesw quantum fields; H35 plus kernelT[35-w] uses70-w fields. Total70 fields, plus any independently retained carrier. T is returned coherently, not erased.',
        excluded=['The map (X,R)->(X+(other*R divmonic), other*R modmonic) still needs a consuming modular implementation.',
            'D must actually be monic with a paid gauge interface.',
            'Weight-dependent bank routing, exact degree flags and controller return are not free.',
            'Counts are exact field-product schedule models; only the fixed-degree17 final embedding currently has a native receipt.',
            'No whole decoder or official panel.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))

if __name__=='__main__':main()
