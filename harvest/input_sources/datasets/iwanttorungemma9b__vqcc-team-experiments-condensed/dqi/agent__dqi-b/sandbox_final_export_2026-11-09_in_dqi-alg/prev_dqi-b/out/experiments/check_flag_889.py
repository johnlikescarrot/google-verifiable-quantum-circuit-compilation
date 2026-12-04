"""Exhaustive local zero-flag phase algebra plus independent native HMR runs."""
import argparse,hashlib,itertools,json,time,sys
sys.path.insert(0, "/home/user/work/out/experiments/source889/tools")
from pathlib import Path
import numpy as np
import kickmix as km
from carry_flag_mbu import retire_zero

class FullWidth:
    def __init__(self,b):self.b=b
    @property
    def num_allocated_qubits(self):return 889
    def __getattr__(self,n):return getattr(self.b,n)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=False);start=time.monotonic();rows=[]
    for n,one_clean in ((3,False),(6,False),(6,True)):
        # All input strings and independent HMR bits: no sampled phase proof.
        combinations=0;negative=0
        for x in itertools.product((0,1),repeat=n):
            f=int(all(x))
            for m,t0,t1,t2 in itertools.product((0,1),repeat=4):
                phase=m*f
                if m:
                    if n==3:phase^=f
                    else:
                        u=x[0]*x[1];v=u*x[2];w=v*x[3]
                        phase^=t0*u ^ t0*x[0]*x[1] ^ w*x[4]*x[5] ^ t1*w ^ t1*v*x[3] ^ t2*v ^ t2*x[0]*x[1]*x[2]
                assert phase==0
                negative+=int(bool(m*f));combinations+=1
        assert negative>0
        if one_clean:
            for x in itertools.product((0,1),repeat=6):
                for d0,d1,m,h in itertools.product((0,1),repeat=4):
                    t=0;z0=d0
                    z0^=x[0]*x[1];t^=z0*x[2];z0^=x[0]*x[1];t^=z0*x[2]
                    assert z0==d0 and t==x[0]*x[1]*x[2]
                    z1=d1;z1^=x[3]*x[4];phase=t*z1*x[5];z1^=x[3]*x[4];phase^=t*z1*x[5]
                    assert z1==d1
                    assert (m*int(all(x)) ^ m*(phase^h*t^h*x[0]*x[1]*x[2]))==0
        b=km.CircuitBuilder();q=b.alloc_qubits(n);f=b.alloc_qubits(1)[0];dirty=b.alloc_qubits(2)if one_clean else[];retire_zero(FullWidth(b)if one_clean else b,q,f,dirty,ceiling=889);c=b.finish_circuit()
        # Flag=zero(q), all possible q, repeated to exercise independent HMR.
        words=np.tile(np.arange(1<<n,dtype=np.uint16),64);shots=len(words)
        data=((words[None,:]>>np.arange(n)[:,None])&1).astype(bool)
        initial=np.concatenate([data,(words==0)[None,:]],axis=0)
        if one_clean:
            dirty_data=((np.arange(shots)[None,:]//(1<<n)>>np.arange(2)[:,None])&1).astype(bool)
            initial=np.concatenate([initial,dirty_data],axis=0)
        for seed in (202611016101,202611016201):
            s=km.Simulator(batch_size=shots,seed=seed);s.use_same_registers_as(c)
            s.write_across_shots(km.array([km.q(i)for i in range(initial.shape[0])]),initial);s.do(c)
            output=s.read_across_shots(km.array([km.q(i)for i in range(c.num_qubits)]));phase=s.read_phase_flipped_across_shots()
            assert np.array_equal(output[:n],data) and not output[n].any() and not phase.any()
            if one_clean:assert np.array_equal(output[n+1:n+3],dirty_data)
            else:assert not output[n:].any()
        rows.append(dict(controls=n,one_clean_two_dirty=one_clean,all_input_HMR_algebra_cases=combinations,missing_phase_canary_rejections=negative,native_shots=2*shots,Q=c.num_qubits,static_T=int(c.operation_statistics().num_toffoli_like)))
    report=dict(status='EXHAUSTIVE_LOCAL_FLAG_MBU_PHASE_AND_NATIVE_PASS',rows=rows,whole_DQI_claim=False,seconds=time.monotonic()-start,compiler_sha256=hashlib.sha256(Path('/home/user/work/out/experiments/source889/tools/carry_flag_mbu.py').read_bytes()).hexdigest())
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
