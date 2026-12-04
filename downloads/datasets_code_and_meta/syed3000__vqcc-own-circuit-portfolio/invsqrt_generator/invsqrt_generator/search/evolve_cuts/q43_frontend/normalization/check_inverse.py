"""Exhaustively test complete physical denormalizer, including its HMR and phase correction."""
from inverse_route import *
def check(base,child,all_inputs):
    s=base.read_text().splitlines();t=child.read_text().splitlines();a=s.index('CSWAP q19 q4 q10');b=s.index('HMR q23 b1193',a);new_end=t.index('HMR q23 b1193',a)
    assert t[:a]==s[:a] and t[new_end:]==s[b:]
    circuits=[km.Circuit('\n'.join(s[a:b])),km.Circuit('\n'.join(t[a:new_end]))]
    xs0,k,n,ss=snap();cards=phys(ss[37396],xs0,k,n)[0]
    wires=[km.q(i)for i in range(43)];bad=0;sign=0;count=0
    for xs in ((np.arange(i,min(i+32768,3133453),dtype=np.int64)for i in range(1,3133453,32768))if all_inputs else [xs0]):
        k=(21-(np.searchsorted(1<<np.arange(23),xs,side='right')-1))//2;n=xs<<(2*k)
        d=np.zeros((43,len(xs)),bool)
        for lane,ws in enumerate(XDATA):
            for j,w in enumerate(ws):d[w]=(n>>(2*j+lane))&1
        for w,m in cards:d[w]=m>>k&1
        res=[]
        for z,c in enumerate(circuits):
            sim=km.Simulator(len(xs),seed=88818+z);sim.write_across_shots(wires,d);sim.do(c);res.append(sim.read_across_shots(wires));sign+=sim.read_phase_flipped_across_shots(out=int).bit_count()
        nd=np.any(res[0]!=res[1],axis=0);bad+=int(nd.sum());count+=len(xs)
        if np.any(nd):print('fail',xs[nd][:15],np.flatnonzero(np.any(res[0]!=res[1],axis=1)));break
    ans=dict(inputs=count,wire_failures=bad,phase_failures=sign);print(ans);return ans
if __name__=='__main__':
    full='--all' in sys.argv
    dst=H/'crt_both_early';r=check(H/'crt_early_phase/invsqrt.kmx',dst/'invsqrt.kmx',full)
    (dst/('inverse_exhaustive.json'if full else 'inverse_smoke.json')).write_text(json.dumps(r,indent=2))
