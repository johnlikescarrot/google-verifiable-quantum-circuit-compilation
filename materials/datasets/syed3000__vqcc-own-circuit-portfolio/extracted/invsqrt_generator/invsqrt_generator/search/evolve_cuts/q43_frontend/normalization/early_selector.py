"""Find a free existing representative of the inverse selection bit before routing."""
from inverse_route import *
sys.path[:0]=[str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src'),str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src/own')]
from free_phase_scan import parse_kmx
from phase_windows import Packed
def scan_early(start=32000,seed=29489,codes=(3,)):
    src=H/'crt_early_phase/invsqrt.kmx';raw=src.read_text().splitlines();end=raw.index('CSWAP q19 q4 q10')
    ops=parse_kmx(src);xs=sample(); n=len(xs);rep=int.from_bytes(bytes([255])*32,'little')
    def lift(v):return sum(rep<<(256*j)for j in range(11)if v>>j&1)
    dest_t=384;ms=[0x303,0x505]
    def ext(x):return sum(((x&m).bit_count()&1)<<j for j,m in enumerate(ms))
    sim=Packed(xs,seed);oo=0;last={j:0 for j in range(43)}
    # Determine last touch before insertion for each possible parking wire; upward relative all interval.
    for i,line in enumerate(raw[:end]):
        op=scan.parse_line(line)
        if op:
            for w in op.qs:last[w]=i
    result=[];cache={}
    for i,ln in enumerate(raw[:end+1]):
        op=scan.parse_line(ln)
        if not op:continue
        if start<=i<end and (op.name in ('CCX','CSWAP','HMR') or i+1==end) and sim.g[-1]==sim.ones:
            spare=[w for w in range(43)if last[w]<i and not sim.q[w]]
            if spare:
                basis={};reps=[];allbits=sim.ones
                for j,value in enumerate(sim.q):
                    if value not in cache:
                        sig=sum((value>>(256*k)&1)<<k for k in range(11));cache[value]=(value^lift(sig),sig)
                    u,t=cache[value];mask=1<<j
                    while u and u.bit_length() in basis:
                        a,b,c=basis[u.bit_length()];u^=a;t^=b;mask^=c
                    if u:basis[u.bit_length()]=u,t,mask
                    elif ext(t):reps.append((t,mask))
                combos=reps+[(a^b,m^q)for a,m in reps for b,q in reps if a<b]
                sols=[(mask.bit_count(),t,mask)for t,mask in combos if ext(t) in codes]
                if sols:
                    _,t,mask=min(sols);result.append(dict(line=i+1,tt=t,mask=mask,spare=spare,free_cost=mask.bit_count()))
        sim.step(ops[oo]);oo+=1
    out=sorted(result,key=lambda v:(v['free_cost'],-v['line']));print('found',len(out),'best',out[:4],flush=True)
    (H/('early_selector_'+''.join(map(str,codes))+'.json')).write_text(json.dumps(out[:100],indent=1))
if __name__=='__main__':scan_early()
