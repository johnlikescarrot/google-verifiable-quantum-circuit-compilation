"""Measure the cached2x2 matrix/vector kernel, with exact bilinear HMR erasure."""
import json, time
import numpy as np
import kickmix as km
import prefix_matrix_screen as P

def main():
    b=km.CircuitBuilder();M=[b.alloc_qubits(24) for _ in range(4)];v=[b.alloc_qubits(24) for _ in range(2)];z=[b.alloc_qubits(24) for _ in range(2)]
    for i in range(2):
        for j in range(2):P.FD.mul24_xor99(b,M[2*i+j],v[j],z[i],P.FD.K)
    f=b.finish_circuit();T=f.operation_statistics().num_toffoli_like
    for i in range(2):
        mask=b.alloc_bits(24);b.hmr(z[i],mask)
        for j in range(2):P.FD.phase_product24(b,M[2*i+j],v[j],mask,P.FD.K)
        b.free(mask)
    c=b.finish_circuit();out=P.W/'out/work/prefix_matrix';c.to_file(out/'matrix_apply_identity.kmb',format='kmb')
    rng=np.random.default_rng(141112);shots=512;data=rng.integers(0,1<<24,size=(shots,6),dtype=np.uint64);t0=time.monotonic()
    s=km.Simulator(batch_size=shots,seed=891,counting_operations=True)
    for j,w in enumerate(M+v):P.FD.write(s,w,data[:,j])
    s.do(f);bad=0
    for i in range(2):
        expect=np.array([P.FD.emul(int(a),int(x))^P.FD.emul(int(bb),int(y)) for a,bb,x,y in zip(data[:,2*i],data[:,2*i+1],data[:,4],data[:,5])],dtype=np.uint64)
        bad+=int(np.count_nonzero(P.FD.read(s,z[i])!=expect))
    ss=km.Simulator(batch_size=shots,seed=893,counting_operations=True)
    for j,w in enumerate(M+v):P.FD.write(ss,w,data[:,j])
    ss.do(c);restored=0
    for j,w in enumerate(M+v):restored+=int(np.count_nonzero(P.FD.read(ss,w)!=data[:,j]))
    dirty=int(ss.read_across_shots(P.FD.combine(z)).any(axis=0).sum());phase=int(ss.read_phase_flipped_across_shots().sum())
    assert T==396 and not(bad or restored or dirty or phase)
    result=dict(claim='harness/measured',T=T,total_Q=c.num_qubits,shots=shots,oracle_failures=bad,value_failures=restored,dirty_failures=dirty,phase_failures=phase,seconds=round(time.monotonic()-t0,2),scope='Generic cached matrix/vector product oracle; does not prove rank optimality or a full native splice.')
    (out/'application_results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main()
