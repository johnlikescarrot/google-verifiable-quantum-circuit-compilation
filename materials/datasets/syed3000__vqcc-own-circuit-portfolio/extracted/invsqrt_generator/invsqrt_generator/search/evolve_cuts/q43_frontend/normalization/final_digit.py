"""Find free interleaved taps for the last prefix product after changing the normalization route."""
from inverse_route import *
sys.path[:0]=[str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src'),str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src/own')]
from free_phase_scan import parse_kmx
from phase_windows import Packed
def inspect(src):
    seq=parse_kmx(src);xs=sample();k=np.repeat(np.arange(11),256);one=(1<<len(k))-1
    sim=Packed(xs,64501);ref=Packed(xs,64501)
    lo=next(j for j,o in enumerate(seq)if o.line=='CCX q36 q1 q21')
    end=next(i for i in range(lo+1,len(seq))if seq[i].line=='CX q21 q20' and i>lo+60)
    bank=Basis();names={};tt=None
    for i,o in enumerate(seq[:end+2]):
        ref.step(o)
        if i==lo:tt=sim.q[36]&sim.q[1]
        if i!=lo:sim.step(o)
        if i<lo and i>600:continue
        if i>=end:continue
        for w,v in enumerate(sim.q):
            mask=bank.express(v)
            if mask is None:
                key=len(names);bank.insert(v,1<<key);names[key]=[i,w]
    sub=Basis()
    for v,tag in bank.data.values():sub.insert(v&((1<<2560)-1),tag)
    print('rank before high k',len(sub.data));delta=[j for j in range(43)if ref.q[j]!=sim.q[j]]
    assert all(ref.q[j]^sim.q[j]==tt for j in delta)
    sol=bank.express(tt);print('prefix last bit',[(int(t),((tt>>(2560+j))&1))for j,t in enumerate(xs[2560:2563])], 'affected',delta,'free tap solution',None if sol is None else [names[j]for j in names if sol>>j&1], 'span',len(names))
    return dict(lo=lo,end=end,affected=delta,terms=None if sol is None else [names[j]for j in names if sol>>j&1])
if __name__=='__main__':
    result=inspect(H/'joint_high_early/invsqrt.kmx');(H/'final_digit.json').write_text(json.dumps(result,indent=1))
