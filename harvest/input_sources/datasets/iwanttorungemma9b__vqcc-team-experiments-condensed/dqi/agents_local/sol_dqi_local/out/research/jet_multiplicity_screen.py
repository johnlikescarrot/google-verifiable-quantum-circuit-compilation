"""General projective Hermite jets, coherent circuits and independent series oracle.

All arithmetic is credited to the unchanged public source under bundle/public_decoder.
This experiment changes the representation: it carries denominator jets explicitly.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import kickmix as km

W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'bundle/public_decoder/tools'))
import reverse_harness as H
FD=H.load_public()
from exp.mul99.kernels import mul24_xor99

def qlinear(b, words, q, reverse=False):
    for i in (range(len(words)) if reverse else reversed(range(len(words)))):
        if not reverse:FD.scalepair(b,words[i],q)
        for j in (1,2):
            if i>=j:b.cx(words[i-j],words[i])
        if reverse:FD.scalepair(b,words[i],FD.inv(q))

def step(b,head,N,D,q,ct,reverse=False):
    if reverse:
        qlinear(b,N,q,True)
        for n,d in zip(N,D):b.swap(n,d)
    # a0 = head.low + (ct+beta)*head.high; h=head.high in the subfield.
    FD.cx(b,head[1],head[0],ct)
    a=FD.combine(head)
    for i in range(len(N)):
        mul24_xor99(b,a,D[i],N[i],FD.K)
        if i:
            FD.ar.mul_xor0(b,head[1],D[i-1][:12],N[i][:12])
            FD.ar.mul_xor0(b,head[1],D[i-1][12:],N[i][12:])
    FD.cx(b,head[1],head[0],ct)
    if not reverse:
        for n,d in zip(N,D):b.swap(n,d)
        qlinear(b,N,q)

def padd(x,y):return [(x[i] if i<len(x) else 0)^(y[i] if i<len(y) else 0) for i in range(max(len(x),len(y)))]
def pmul(x,y,r):
    z=[0]*r
    for i,a in enumerate(x):
        for j,b in enumerate(y):
            if i+j<r:z[i+j]^=FD.emul(a,b)
    return z

def classical(heads,N,D,ct,qs,r):
    for head,q in zip(heads,qs):
        h=int(head[1]);a=int(head[0])^FD.mul(ct,h)^(h<<12)
        N,D=pmul([q,1,1],D,r),padd(N,pmul([a,h],D,r))
    return N,D

def main():
    out=W/'out/work/jet_multiplicity';out.mkdir(exist_ok=True)
    rows=[];shots=256;count=8;rng=np.random.default_rng(91311);t0=time.monotonic()
    for r in range(1,5):
        b=km.CircuitBuilder()
        heads=[[b.alloc_qubits(12),b.alloc_qubits(12)] for _ in range(count)]
        N=[b.alloc_qubits(24) for _ in range(r)];D=[b.alloc_qubits(24) for _ in range(r)]
        b.x(D[0][0]);ct=FD.groups[8]['c'];qs=[FD.ks[i]^FD.groups[8]['kap'] for i in range(count)]
        for head,q in zip(heads,qs):step(b,head,N,D,q,ct)
        fwd=b.finish_circuit()
        for head,q in reversed(list(zip(heads,qs))):step(b,head,N,D,q,ct,True)
        b.x(D[0][0]);circ=b.finish_circuit();circ.to_file(out/f'jet{r}_roundtrip.kmb',format='kmb')
        vals=rng.integers(0,4096,size=(shots,count,2),dtype=np.uint64)
        inp=rng.integers(0,1<<24,size=(shots,r),dtype=np.uint64);inp[:32,0]=0
        ss=km.Simulator(batch_size=shots,seed=10+r,counting_operations=True)
        for i,head in enumerate(heads):
            for j,x in enumerate(head):FD.write(ss,x,vals[:,i,j])
        for i,x in enumerate(N):FD.write(ss,x,inp[:,i])
        ss.do(fwd)
        expected_fail=0
        gotN=[FD.read(ss,x) for x in N];gotD=[FD.read(ss,x) for x in D]
        for lane in range(shots):
            en,ed=classical(vals[lane],list(map(int,inp[lane])),[1]+[0]*(r-1),ct,qs,r)
            expected_fail+=int(any(int(g[lane])!=e for g,e in zip(gotN,en)) or any(int(g[lane])!=e for g,e in zip(gotD,ed)))
        s=km.Simulator(batch_size=shots,seed=100+r,counting_operations=True)
        for i,head in enumerate(heads):
            for j,x in enumerate(head):FD.write(s,x,vals[:,i,j])
        for i,x in enumerate(N):FD.write(s,x,inp[:,i])
        s.do(circ)
        vf=0
        for i,head in enumerate(heads):
            for j,x in enumerate(head):vf+=int(np.count_nonzero(FD.read(s,x)!=vals[:,i,j]))
        for i,x in enumerate(N):vf+=int(np.count_nonzero(FD.read(s,x)!=inp[:,i]))
        dirty=int(s.read_across_shots(FD.combine(D)).any(axis=0).sum());phase=int(s.read_phase_flipped_across_shots().sum())
        T=fwd.operation_statistics().num_toffoli_like
        row=dict(multiplicity=r,heads=count,T_forward=T,T_per_head=T/count,T_roundtrip=s.operation_statistics().num_toffoli_like/shots,
                 persistent_gauge_qubits=24*r,fragment_total_Q=circ.num_qubits,shots=shots,
                 independent_oracle_failures=expected_fail,value_failures=vf,dirty_failures=dirty,phase_failures=phase)
        assert not(expected_fail or vf or dirty or phase),row
        rows.append(row);print(json.dumps(row),flush=True)
    unit={row['multiplicity']:row['T_per_head'] for row in rows}
    schedules=[]
    for r in [1,2,3,4]:
        chunks=[r]*(35//r)+([35%r] if 35%r else [])
        prior=0;F=0;return_count=0
        for k in chunks:
            F+=max(0,prior-1)*unit[k]
            return_count+=max(0,prior-2)
            prior+=k
        # r=1 explicitly uses scalar-return erasure like the native projective family.
        # For r>=2 omit gauge cleanup altogether to make their price optimistic.
        G=99*return_count if r==1 else 0
        local_T=2*F+G
        Q=max(892,840+24*r)
        T_total=394193-58742-96180+local_T
        schedules.append(dict(multiplicity=r,chunks=chunks,chain_T_each_direction=F,scalar_cleanup_T=G,
                              native_other_sections_T=394193-58742-96180,conditional_total_T=T_total,Q_floor=Q,
                              conditional_score_ratio=(Q/892)**2*T_total/394193,
                              omission='All local jet inversions, normalization, flags, gauge closure (except r=1 scalar return) omitted; native synthesis/convert/scan costs assumed unchanged. This is a priced schedule screen, not a full native candidate.'))
    result=dict(claim='harness/measured fragments; estimate for assembled geometry',rows=rows,geometry_prices=schedules,seconds=round(time.monotonic()-t0,2),
                limitation='General raw jet representation. Source r=2 uses a better Wronskian representation; no lower bound on other jet compressions is claimed.')
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'geometry_prices':schedules}),flush=True)

if __name__=='__main__':main()
