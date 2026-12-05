"""In-place reciprocal-series transform for the q->A shared-H route.

The monic reversed odd modulus is F(t)=1+o_1 t+...+o_16 t^16. Its inverse
H=1/F has sparse characteristic-two coefficient polynomials. Since
h_k=o_k+P_k(o_1,...,o_{k-1}), applying the shears from high k to low k
overwrites the O bank with H; the reverse order restores O. This probe checks
the symbolic identities classically and compiles the shear network as a small
kickmix circuit. It is not a full q->A converter.
"""
import json, random, sys, time
from functools import lru_cache
from pathlib import Path

import numpy as np
import kickmix as km

ROOT=Path(__file__).resolve().parent
SRC=Path('/home/user/work/bundle/dqi_release_source/datasets/qcc-dqi-nonempty-projective-lean-source-v3/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source')
sys.path.insert(0,str(SRC/'playbook/kit/decoder/exp/arithmetic'))
sys.modules['circ']=km
import field as ar

N=16

def inverse_terms():
    H=[{()}]
    for k in range(1,N+1):
        out=set()
        for i in range(1,k+1):
            for term in H[k-i]:
                t=tuple(sorted(term+(i,)))
                if t in out:out.remove(t)
                else:out.add(t)
        H.append(out)
    return H

def exp_vector(term):
    return tuple(sorted((i,term.count(i)) for i in set(term)))

def norm(v): return tuple((i,e) for i,e in v if e)

def splits(m):
    if not m:return
    variables=[i for i,_ in m]; powers=[e for _,e in m]
    def rec(j,u,v):
        if j==len(m):
            a,b=norm(tuple(zip(variables,u))),norm(tuple(zip(variables,v)))
            if a and b and a<=b:yield a,b
            return
        for x in range(powers[j]+1):yield from rec(j+1,u+[x],v+[powers[j]-x])
    yield from rec(0,[],[])

@lru_cache(None)
def product_count(m):
    if sum(e for _,e in m)==1:return 0
    best=product_count(tuple((i,e//2) for i,e in m)) if all(e%2==0 for _,e in m) else 999
    for a,b in splits(m):best=min(best,product_count(a)+product_count(b)+1)
    return best

@lru_cache(None)
def plan(m):
    """Return (Toffoli-like products, extra scratch, operation, children)."""
    c=product_count(m)
    if c==0:return 0,0,('free',),()
    choices=[]
    if all(e%2==0 for _,e in m):
        child=tuple((i,e//2) for i,e in m)
        if product_count(child)==c:
            size=0 if child==((m[0][0],1),) else 1
            child_cost,child_need=plan(child)[:2]
            choices.append((2*child_cost,size+child_need,('square',),(child,)))
    for a,b in splits(m):
        if product_count(a)+product_count(b)+1!=c:continue
        sa=0 if a==((a[0][0],1),) else 1
        sb=0 if b==((b[0][0],1),) else 1
        ca,na=plan(a)[:2];cb,nb=plan(b)[:2]
        peak_ab=max(sa+na,sa+sb+nb,sa+sb)
        peak_ba=max(sb+nb,sb+sa+na,sb+sa)
        if peak_ab<=peak_ba:children,peak=(a,b),peak_ab
        else:children,peak=(b,a),peak_ba
        choices.append((2*(ca+cb)+1,peak,('product',),children))
    assert choices,(m,c)
    return min(choices,key=lambda x:(x[0],x[1]))

def is_direct(m): return len(m)==1 and m[0][1]==1

def direct_variable(m): return m[0][0]

def frobenius_columns(f,shift):
    power=1<<shift
    return [f.pow(1<<i,power) for i in range(12)]

def build_circuit(shots=8,seed=202611090530,roundtrip=False):
    f=km.GF2Field(12);terms=inverse_terms();b=km.CircuitBuilder()
    o=[b.alloc_qubits(12) for _ in range(N+1)]; scratch=[b.alloc_qubits(12) for _ in range(3)]
    free=list(scratch); max_live=0;products=0

    def take():
        nonlocal max_live
        if not free:raise RuntimeError('scratch pool exhausted')
        w=free.pop();max_live=max(max_live,len(scratch)-len(free));return w
    def release(w):free.append(w)
    def emit(m,target):
        nonlocal products
        c=product_count(m)
        if c==0:
            var,e=m[0]
            if e==1:b.cx(o[var],target)
            else:ar.linear_xor(b,o[var],target,frobenius_columns(f,e.bit_length()-1))
            return
        _,_,kind,children=plan(m)
        if kind[0]=='square':
            child=children[0]
            if is_direct(child):
                var=direct_variable(child)
                ar.linear_xor(b,o[var],target,frobenius_columns(f,1))
            else:
                tmp=take();emit(child,tmp)
                ar.linear_xor(b,tmp,target,frobenius_columns(f,1))
                emit(child,tmp);release(tmp)
            return
        a,bm=children
        temps=[]
        def operand(x):
            if is_direct(x):return o[direct_variable(x)]
            tmp=take();temps.append((x,tmp));emit(x,tmp);return tmp
        va=operand(a);vb=operand(bm)
        ar.mul_xor(b,va,vb,target);products+=1
        for x,tmp in reversed(temps):emit(x,tmp);release(tmp)

    def transform(descending):
        ks=range(N,0,-1) if descending else range(1,N+1)
        for k in ks:
            for term in sorted(terms[k]-{(k,)}):
                emit(exp_vector(term),o[k])
    transform(True)
    if roundtrip:transform(False)
    assert len(free)==len(scratch)
    expected_products=sum(plan(exp_vector(t))[0]
                          for k in range(1,N+1) for t in terms[k]-{(k,)})
    assert products==expected_products*(2 if roundtrip else 1),(products,expected_products,roundtrip)
    circuit=b.finish_circuit();data={q for word in o for q in word}
    anc=km.array([km.q(i) for i in range(circuit.num_qubits) if km.q(i) not in data])
    rng=random.Random(seed);words=[[1]+[rng.randrange(4096) for _ in range(N)] for _ in range(shots)]
    sim=km.Simulator(batch_size=shots,debug_print=False,counting_operations=True,seed=seed+17)
    sim.use_same_registers_as(circuit)
    bits=np.array([[(row[i]>>k)&1 for row in words] for i in range(N+1) for k in range(12)],dtype=bool)
    sim.write_across_shots(km.array([q for word in o for q in word]),bits)
    t0=time.time();sim.do(circuit);wall=time.time()-t0
    gotbits=sim.read_across_shots(km.array([q for word in o for q in word]))
    got=[[sum(int(gotbits[i*12+k,s])<<k for k in range(12)) for i in range(N+1)] for s in range(shots)]
    dirty=sim.read_across_shots(anc).any(axis=0) if len(anc) else np.zeros(shots,dtype=bool)
    phase=sim.read_phase_flipped_across_shots()
    expected=[]
    for row in words:
        if roundtrip:expected.append(row)
        else:
            h=[1]+[0]*N
            for k in range(1,N+1):
                v=0
                for i in range(1,k+1):v ^= f.mul(row[i],h[k-i])
                h[k]=v
            expected.append(h)
    failures={'value':sum(got[s]!=expected[s] for s in range(shots)),
              'dirty':int(dirty.sum()),'phase':int(phase.sum())}
    first_bad=next((i for i in range(shots) if got[i]!=expected[i]),None)
    stats=sim.operation_statistics()
    return {'roundtrip':roundtrip,'shots':shots,'failures':failures,
         'GF12_products_per_direction':expected_products,
            'T_per_direction_at_42T_per_product':expected_products*42,
            'toffoli_like_total':stats.num_toffoli_like,
            'toffoli_like_per_shot':stats.num_toffoli_like//shots,
            'num_qubits':circuit.num_qubits,'extra_qubits':circuit.num_qubits-len(data),
            'scratch_words_allocated':len(scratch),'scratch_words_peak':max_live,
            'sim_seconds':round(wall,3),
            'first_bad_got':got[first_bad] if first_bad is not None else None,
            'first_bad_expected':expected[first_bad] if first_bad is not None else None}

def main():
    terms=inverse_terms();term_count=sum(len(terms[k]-{(k,)}) for k in range(1,N+1))
    product_hist={str(k):sum(1 for i in range(1,N+1) for t in terms[i]-{(i,)} if product_count(exp_vector(t))==k)
                  for k in range(4)}
    f=km.GF2Field(12);rng=random.Random(202611090529);classical_ok=True
    for _ in range(256):
        row=[1]+[rng.randrange(4096) for _ in range(N)];original=row[:]
        for k in range(N,0,-1):
            for term in terms[k]-{(k,)}:
                z=1
                for var,e in exp_vector(term):z=f.mul(z,f.pow(row[var],e))
                row[k]^=z
        h=[1]+[0]*N
        for k in range(1,N+1):
            for i in range(1,k+1):h[k]^=f.mul(original[i],h[k-i])
        classical_ok &= row==h
        for k in range(1,N+1):
            for term in terms[k]-{(k,)}:
                z=1
                for var,e in exp_vector(term):z=f.mul(z,f.pow(row[var],e))
                row[k]^=z
        classical_ok &= row==original
    start=time.time();forward=build_circuit(roundtrip=False);roundtrip=build_circuit(seed=202611090531,roundtrip=True)
    out={'evidence':'symbolic characteristic-two identity plus kickmix in-place unitary component; not a complete q->A converter',
         'degree':17,'dynamic_reciprocal_coefficients':16,'source_terms':term_count,
         'nonlinear_monomial_product_histogram':product_hist,
         'inplace_products_per_direction':forward['GF12_products_per_direction'],
         'inplace_T_per_direction':forward['T_per_direction_at_42T_per_product'],
         'compute_then_restore_products':forward['GF12_products_per_direction']+roundtrip['GF12_products_per_direction'],
         'compute_then_restore_T':forward['T_per_direction_at_42T_per_product']+roundtrip['T_per_direction_at_42T_per_product'],
         'output_bank_alternative_products_per_direction':46,
         'output_bank_compute_and_uncompute_products':92,
         'saved_reciprocal_words':17,
         'classical_identity_cases':256,'all_classical_cases_pass':classical_ok,
         'all_circuit_cases_pass':not any(forward['failures'].values()) and not any(roundtrip['failures'].values()),
         'forward_circuit':forward,'roundtrip_circuit':roundtrip,
         'elapsed_seconds':round(time.time()-start,3),
         'scope':'The bank is transformed from reversed O coefficients into H in place, then restored by reversing the shears. This trades extra T count for 17 fewer reciprocal words. The Toom product/quotient banks and full converter phase/liveness remain unsolved.'}
    (ROOT/'q_to_a_reciprocal_inplace_probe.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
