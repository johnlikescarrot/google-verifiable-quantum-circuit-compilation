"""Emitted polynomial-prefix cache, all-input roundtrip and storage/cost screen.

Uses the credited public GF arithmetic; original files/notices remain unmodified.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import kickmix as km

W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'bundle/public_decoder/tools'))
import reverse_harness as H
FD=H.load_public()
from exp.convert import kernels as CV

def constant_fill(b, value, words):
    for v,w in zip(value,words):
        for j in FD.ar.bits(v):b.x(w[j])

def qcopy(b, q, source, target):
    if source['kind']=='const':
        constant_fill(b,FD.pmul(source['coeff'],q),target)
    else:
        for i,w in enumerate(source['words']):
            for j,c in enumerate(q):FD.cx(b,w,target[i+j],c)

def extend_q(b, words, q):
    n=len(words);pad=[b.alloc_qubits(12),b.alloc_qubits(12)];out=words+pad
    rows=[[0]*(n+2) for _ in range(n+2)]
    for i in range(n):
        for j,c in enumerate(q):rows[i+j][i]=c
    rows[n][n]=rows[n+1][n+1]=1
    FD.linear_words(b,out,rows)
    def undo():
        FD.linear_words(b,out,rows,True)
        for x in pad:b.free(x)
    return out,undo

def product_add(b, a, current, target, reverse=False):
    if current['kind']=='const':
        for i,x in enumerate(a):
            for j,c in enumerate(current['coeff']):FD.cx(b,x,target[i+j],c)
    else:CV.convolution_xor(b,a,current['words'],target,reverse)

def advance(b, previous, current, a, q, undo_stack):
    if previous['kind']=='cache':
        target,uq=extend_q(b,previous['words'],q)
        product_add(b,a,current,target)
        def undo():product_add(b,a,current,target,True);uq()
    else:
        p_len=len(previous.get('words',previous.get('coeff',[])))
        c_len=len(current.get('words',current.get('coeff',[])))
        target=[b.alloc_qubits(12) for _ in range(max(p_len+2,c_len+1))]
        qcopy(b,q,previous,target);product_add(b,a,current,target)
        def undo():
            product_add(b,a,current,target,True);qcopy(b,q,previous,target)
            for x in target:b.free(x)
    undo_stack.append(undo)
    return {'kind':'cache','words':target}

def prefix(b,heads):
    undo=[]
    Cprev={'kind':'const','coeff':[1]}
    C={'kind':'alias','words':heads[1]}
    Dprev={'kind':'alias','words':heads[0]}
    # D2 = q0 + a1*a0; construct with the same primitive as later steps.
    one={'kind':'const','coeff':[1]}
    D=advance(b,one,Dprev,heads[1],[FD.ks[0],1,1],undo)
    for j in range(2,len(heads)):
        q=[FD.ks[j-1],1,1]
        Cnext=advance(b,Cprev,C,heads[j],q,undo)
        Dnext=advance(b,Dprev,D,heads[j],q,undo)
        Cprev,C=C,Cnext;Dprev,D=D,Dnext
    def inverse():
        for f in reversed(undo):f()
    return (Cprev,Dprev,C,D),inverse

def read_words(sim,words):return np.stack([FD.read(sim,w) for w in words],axis=1)

def classical_prefix(heads):
    cp=[1];c=[0];dp=[0];d=[1];lastq=[1]
    for j,a in enumerate(heads):
        cn=FD.add(FD.pmul(lastq,cp),FD.pmul(a,c))
        dn=FD.add(FD.pmul(lastq,dp),FD.pmul(a,d))
        cp,c=c,cn;dp,d=d,dn;lastq=[FD.ks[j],1,1]
    return [cp,dp,c,d]

def main():
    out=W/'out/work/prefix_matrix';out.mkdir(exist_ok=True)
    rows=[];shots=128;rng=np.random.default_rng(91611);t0=time.monotonic()
    for n in range(2,9):
        b=km.CircuitBuilder();heads=[[b.alloc_qubits(12),b.alloc_qubits(12)] for _ in range(n)]
        polys,undo=prefix(b,heads);fwd=b.finish_circuit();cache_peak=fwd.num_qubits-24*n
        undo();circ=b.finish_circuit();circ.to_file(out/f'prefix{n}_roundtrip.kmb',format='kmb')
        vals=rng.integers(0,4096,size=(shots,n,2),dtype=np.uint64)
        s=km.Simulator(batch_size=shots,seed=n,counting_operations=True)
        for i in range(n):
            for j in range(2):FD.write(s,heads[i][j],vals[:,i,j])
        s.do(fwd)
        failures=0
        for lane in range(shots):
            expected=classical_prefix(vals[lane].tolist())
            for p,e in zip(polys,expected):
                if p['kind']=='const':got=p['coeff']
                else:got=[int(FD.read(s,w)[lane]) for w in p['words']]
                if FD.trim(got)!=FD.trim(e):failures+=1
        # A fresh simulator checks the complete inverse with independent HMR outcomes.
        ss=km.Simulator(batch_size=shots,seed=200+n,counting_operations=True)
        for i in range(n):
            for j in range(2):FD.write(ss,heads[i][j],vals[:,i,j])
        ss.do(circ)
        wrong=0
        for i in range(n):
            for j in range(2):wrong+=int(np.count_nonzero(FD.read(ss,heads[i][j])!=vals[:,i,j]))
        anc=km.array([km.q(i) for i in range(24*n,circ.num_qubits)])
        dirty=int(ss.read_across_shots(anc).any(axis=0).sum())
        phase=int(ss.read_phase_flipped_across_shots().sum())
        T=fwd.operation_statistics().num_toffoli_like
        row=dict(heads=n,cache_qubits=cache_peak,T_construct=T,T_roundtrip=ss.operation_statistics().num_toffoli_like/shots,
                 matrix_coeff_failures=failures,value_failures=wrong,dirty_failures=dirty,phase_failures=phase,shots=shots,
                 scalar_apply_T=99*n,general_cached_apply_T=396,
                 optimistic_Q=840+cache_peak,
                 optimistic_score_ratio_if_entire_unextract_free=((840+cache_peak)/892)**2*(394193-96180)/394193)
        assert not(failures or wrong or dirty or phase),row
        rows.append(row);print(json.dumps(row),flush=True)
    result=dict(claim='harness/measured',rows=rows,seconds=round(time.monotonic()-t0,2),
                limitations='Only this explicit cache representation. No compressed-prefix lower bound. Width floor omits ALL active scratch and every cache-construction gate, and deletes the entire native unextract, so it is deliberately favorable to the cache.')
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
