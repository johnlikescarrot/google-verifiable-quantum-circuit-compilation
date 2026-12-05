"""Measured discrepancy and storage floor for intact-syndrome BM.

This is a cost screen, not a complete BM decoder. It deliberately prices every
other operation at zero. Arithmetic uses credited public field primitives.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import kickmix as km

W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'bundle/public_decoder/tools'))
import reverse_harness as H
FD=H.load_public()

def main():
    out=W/'out/work/bm_storage';out.mkdir(exist_ok=True)
    b=km.CircuitBuilder()
    S=[b.alloc_qubits(12) for _ in range(70)]
    C=[b.alloc_qubits(12) for _ in range(35)]
    B=[b.alloc_qubits(12) for _ in range(35)]
    d=b.alloc_qubits(12)
    rng=np.random.default_rng(113911);shots=256
    sv=rng.integers(0,4096,size=(shots,70),dtype=np.uint64)
    cv=rng.integers(0,4096,size=(shots,35),dtype=np.uint64)
    bv=rng.integers(0,4096,size=(shots,35),dtype=np.uint64)
    sim=km.Simulator(batch_size=shots,counting_operations=True,seed=104)
    for j,x in enumerate(S):FD.write(sim,x,sv[:,j])
    for j,x in enumerate(C):FD.write(sim,x,cv[:,j])
    for j,x in enumerate(B):FD.write(sim,x,bv[:,j])
    rows=[];whole=km.Circuit();t0=time.monotonic()
    for n in range(70):
        b=km.CircuitBuilder();b.alloc_qubits(1692)
        b.cx(S[n],d)
        for i in range(1,min(35,n)+1):FD.ar.mul_xor0(b,C[i-1],S[n-i],d)
        part=b.finish_circuit();whole+=part
        sim.do(part)
        got=FD.read(sim,d);expect=sv[:,n].copy()
        for i in range(1,min(35,n)+1):
            expect^=np.array([FD.mul(int(x),int(y)) for x,y in zip(cv[:,i-1],sv[:,n-i])],dtype=np.uint64)
        vf=int(np.count_nonzero(got!=expect))
        T=part.operation_statistics().num_toffoli_like
        assert T==42*min(35,n)
        # Exact bilinear measurement erasure: no data-dependent Z measurement.
        b=km.CircuitBuilder();b.alloc_qubits(1692)
        m=b.alloc_bits(12);b.hmr(d,m);b.cz(S[n],m)
        for i in range(1,min(35,n)+1):FD.ar.phase_product(b,C[i-1],S[n-i],m)
        b.free(m)
        part=b.finish_circuit();whole+=part;sim.do(part)
        dirty=int(sim.read_across_shots(km.array(d)).any(axis=0).sum())
        phase=int(sim.read_phase_flipped_across_shots().sum())
        assert not(vf or dirty or phase),(n,vf,dirty,phase)
        rows.append(dict(n=n,products=min(35,n),T=T,value_failures=vf,dirty_failures=dirty,phase_failures=phase))
    circ=whole;circ.to_file(out/'discrepancies_identity.kmb',format='kmb')
    restored=0
    for words,values in [(S,sv),(C,cv),(B,bv)]:
        for j,x in enumerate(words):restored+=int(np.count_nonzero(FD.read(sim,x)!=values[:,j]))
    measured_T=sim.operation_statistics().num_toffoli_like/shots
    assert measured_T==76440 and not restored
    scan=44264.6875;Qfloor=1680;Tfloor=measured_T+scan
    result=dict(claim='harness/measured discrepancy kernels; exact-proof cost bound for this intact-syndrome schedule',
                shots=shots,rows=rows,discrepancy_T=measured_T,emitted_Q=circ.num_qubits,persistent_Q_floor=Qfloor,
                all_input_storage_restoration_failures=restored,seconds=round(time.monotonic()-t0,2),
                native_scan_mean_T=scan,optimistic_total_T=Tfloor,
                optimistic_score_ratio=(Qfloor/892)**2*Tfloor/394193,
                omitted_work='Every locator update, auxiliary update, division, branch, history, reverse, synthesis and residue conversion is FREE in this floor.',
                limitations='No statement about in-place BM encodings, faster discrepancy tensors, or a different scan. This emitted schedule retains S and two full locator polynomials.')
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)

if __name__=='__main__':main()
