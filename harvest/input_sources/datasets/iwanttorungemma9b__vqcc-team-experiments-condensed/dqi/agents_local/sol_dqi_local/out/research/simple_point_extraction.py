"""Complete35-simple-point extraction roundtrip with deferred projective gauges.

Research stage, not an end-to-end decoder. Original arithmetic/phase oracles:
bundle/public_decoder/NOTICE.md and all credited source notices there.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import kickmix as km
W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'bundle/public_decoder/tools'))
import reverse_harness as H
FD=H.load_public()
from exp.mul99.schedules import divide_lowwidth369
from exp.phase24_tradeoff.kernel import phase_inverse24_extension118

cs=[2*g for g in range(35)]
kap=[FD.mul(c,c)^c^FD.K for c in cs]
assert len(set(kap))==35

def scalar(b,head,N,D,q,ct,reverse=False,first=False):
    if reverse:FD.scalepair(b,N,FD.inv(q));b.swap(N,D)
    FD.cx(b,head[1],head[0],ct)
    if first:b.cx(FD.combine(head),N)
    else:FD.mul24_xor99(b,FD.combine(head),D,N,FD.K)
    FD.cx(b,head[1],head[0],ct)
    if not reverse:b.swap(N,D);FD.scalepair(b,N,q)

def stage(b,words,reverse=False,token=None):
    tokens=[] if not reverse else token
    for g in (reversed(range(1,35)) if reverse else range(1,35)):
        N=FD.combine(words[g]);D=b.alloc_qubits(24);b.x(D[0]);qs=[kap[h]^kap[g] for h in range(g)]
        if not reverse:
            for h,q in enumerate(qs):scalar(b,words[h],N,D,q,cs[g],first=h==0)
            pole=FD.zero_flag(b,D);b.cswap(pole,N,D)
            divide_lowwidth369(b,N,D,FD.K)
            m=b.alloc_bits(24);b.hmr(D,m);b.free(D)
            tokens.append((pole,m))
        else:
            pole,mask=tokens[g-1];b.cswap(pole,N,D)
            for h in reversed(range(1,g)):scalar(b,words[h],N,D,qs[h],cs[g],True)
            # Do not multiply by head0 before normalizing the reverse gauge.
            FD.scalepair(b,N,FD.inv(qs[0]));b.swap(N,D)
            divide_lowwidth369(b,N,D,FD.K)
            FD.cx(b,words[0][1],words[0][0],cs[g]);b.cx(FD.combine(words[0]),N);FD.cx(b,words[0][1],words[0][0],cs[g])
            fresh=b.alloc_bits(24);b.hmr(D,fresh);b.free(D)
            D=b.alloc_qubits(24);b.x(D[0])
            for h,q in enumerate(qs):scalar(b,words[h],N,D,q,cs[g],first=h==0)
            b.cswap(pole,N,D);b.cz(D,mask);b.free(mask)
            phase_inverse24_extension118(b,D,fresh,FD.K);b.free(fresh)
            b.cswap(pole,N,D);FD.clear_flag(b,D,pole)
            for h in reversed(range(g)):scalar(b,words[h],N,D,qs[h],cs[g],True,first=h==0)
            b.x(D[0]);b.free(D)
    return tokens

def build():
    b=km.CircuitBuilder();words=[[b.alloc_qubits(12),b.alloc_qubits(12)] for _ in range(35)]
    token=stage(b,words);forward=b.finish_circuit();stage(b,words,True,token)
    return forward,b.finish_circuit(),words

def eval_head(a,c):return (a&4095)^FD.mul(a>>12,c)^((a>>12)<<12)

def make_inputs(shots,seed,force_poles):
    rng=np.random.default_rng(seed);values=rng.integers(0,1<<24,size=(shots,35),dtype=np.uint64)
    expected=values.copy();forced=0
    # Every lane chooses one independent group to force into the pole chart.
    # Classical setup uses actual earlier extracted heads, not raw input values.
    for lane in range(shots):
        target=(lane%34)+1 if force_poles else -1
        for g in range(1,35):
            A,B,C,D=1,0,0,1
            for h in range(g):
                a=eval_head(int(expected[lane,h]),cs[g]);q=kap[h]^kap[g]
                A,B,C,D=FD.emul(q,C),FD.emul(q,D),A^FD.emul(a,C),B^FD.emul(a,D)
            if g==target and C:
                values[lane,g]=FD.emul(D,FD.einv(C));forced+=1
            u=int(values[lane,g]);n=FD.emul(A,u)^B;d=FD.emul(C,u)^D
            if not d:n,d=d,n
            assert d
            expected[lane,g]=FD.emul(n,FD.einv(d))
    return values,expected,forced

def run(circ,words,values,seed,expected=None,roundtrip=False):
    shots=len(values);s=km.Simulator(batch_size=shots,counting_operations=True,seed=seed)
    for g in range(35):FD.write(s,FD.combine(words[g]),values[:,g])
    s.do(circ);bad=np.zeros(shots,dtype=bool)
    compare=values if roundtrip else expected
    for g in range(35):bad|=FD.read(s,FD.combine(words[g]))!=compare[:,g]
    row={'shots':shots,'value_failures':int(bad.sum()),'mean_T':s.operation_statistics().num_toffoli_like/shots,'Q':circ.num_qubits}
    if roundtrip:
        anc=km.array([km.q(i) for i in range(840,circ.num_qubits)])
        row['dirty_failures']=int(s.read_across_shots(anc).any(axis=0).sum());row['phase_failures']=int(s.read_phase_flipped_across_shots().sum())
    return row

def main():
    out=W/'out/work/simple_points';out.mkdir(exist_ok=True);t0=time.monotonic()
    f,c,words=build();c.to_file(out/'extract_roundtrip.kmb',format='kmb')
    rows=[]
    for forced in [False,True]:
        values,expected,count=make_inputs(256,1159+int(forced),forced)
        fw=run(f,words,values,87,expected)
        rt=run(c,words,values,89,roundtrip=True)
        assert not any(rt[k] for k in ['value_failures','dirty_failures','phase_failures']),rt
        assert not fw['value_failures'],fw
        row={'forced_poles':count,'forward':fw,'roundtrip':rt,'reverse_mean_T':rt['mean_T']-fw['mean_T']}
        rows.append(row);print(json.dumps(row),flush=True)
    result={'claim':'harness/measured complete extraction stage; not a full decoder','rows':rows,'seconds':round(time.monotonic()-t0,2),
            'static_T':c.operation_statistics().num_toffoli_like,'Q':c.num_qubits,
            'native_extract_plus_unextract_mean_T':58742+96179.83984375,
            'conclusion':'Simple-point35-node replacement grows both executed T and Q. Other sections were not rebuilt.'}
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)

if __name__=='__main__':main()
