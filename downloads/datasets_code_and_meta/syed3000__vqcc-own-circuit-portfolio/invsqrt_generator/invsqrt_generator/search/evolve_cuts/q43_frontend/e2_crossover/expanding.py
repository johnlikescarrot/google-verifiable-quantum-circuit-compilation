"""Splice the expanding 3,4,5,6,7,8-bit accumulator into F16+'s first coefficient."""
from peek import *
import hashlib,kickmix as km
from row_fuse import A,table
def verify_windows():
    record=[]
    for i in range(5):
        w=i+3;delta=table(0,i+1);r=np.arange(1<<(i+1))[None,:];s=r>>i
        delta=delta*(1-2*s);p=A[:,None]+delta
        top0=A[:,None]>>(w-1)&1;cur=p>>(w-1)&1
        carry=(s^top0)&(1^s^cur);real=(p>>w)^(A[:,None]>>w)
        assert not np.any((real&1)!=carry)
        record.append(dict(row=i,width=w,all_root_codes=4096,carry_mismatches=0))
    return record
def locate(src,l,h):
    rows=oplines[l-1:h];starts=[i for i,o in enumerate(src)if o==rows[0] and src[i:i+len(rows)]==rows]
    if len(starts)!=1:raise AssertionError(('lost native anchor',l,h,len(starts)))
    return starts[0]
def compile(parent,dest):
    body=parent.read_text().splitlines();reg=[21,34,36,0,30,32,28,35];r2=[16,17,18,0,21,29,27,9]
    first=locate(body,3175,3570);second=locate(body,24865,24884)
    old=oplines[3174:3570];rec=[];mods={3175:[f'CX q{reg[2]} q29']};removed=0
    intervals=[(3204,3218),(3264,3275),(3330,3338),(3402,3407),(3480,3482)]
    for i,(lo,hi) in enumerate(intervals):
        w=i+3;sign=10+i;v=reg[w-1];nxt=reg[w];s=29;tmp=20
        prior=scan.parse_line(oplines[lo-1]);c=prior.qs[0];assert prior.name=='CCX' and prior.qs[1]==v
        ms=[scan.parse_line(z)for z in oplines[lo-1:hi] if z.startswith('HMR')];assert ms[0].qs==[c]or ms[0].qs==(c,)
        prog=[f'CX q{c} q{v}',f'HMR q{c} b{ms[0].bs[0]}']+[f'BIT_STORE0 b{op.bs[0]}'for op in ms[1:]]
        mods[lo]=prog
        for j in range(lo+1,hi+1):mods[j]=[]
        fmask=[f'CX q{sign} q{s}',f'CX q{sign} q{v}',f'X q{v}']
        new=[f'CX q{nxt} q{tmp}']+fmask+[f'CCX q{s} q{v} q{nxt}']+fmask[::-1]+[f'HMR q{s} b{28000+i}',f'SWAP q{tmp} q{s}']
        assert oplines[hi+7]==f'CX q{sign} q35'
        mods[hi+8]=[oplines[hi+7]]+new
        add=sum(z.startswith('CCX')for z in oplines[lo-1:hi])-1;removed+=add
        rec.append([i,add,[x.bs[0]for x in ms[1:]]])
    replacement=[s for i in range(3175,3571)for s in mods.get(i,[oplines[i-1]])]
    body[second:second]=[f'Z q{r2[i+2]} if b{28000+i}'for i in range(5)]
    body[first:first+len(old)]=replacement
    dest.mkdir(exist_ok=True);text='\n'.join(body)+'\n';(dest/'invsqrt.kmx').write_text(text);km.Circuit(text).to_file(str(dest/'invsqrt.kmb'),format='kmb')
    out=dict(parent=hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest(),sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest(),delta_unconditional_toffolis=-removed,windows=verify_windows(),taps=rec,tip='First coefficient only; older inverse replay preserved lower carry records and reads zero for omitted carries.')
    (dest/'build.json').write_text(json.dumps(out,indent=2)+'\n');return out
def smoke(parent,dest,count):
    rng=np.random.default_rng(82461);xs=np.r_[np.arange(1,150),[3133452,13994],rng.integers(1,3133453,count),sample()].astype(np.uint64)
    bs=[km.q(i)for i in range(43)];ini=((xs[None,:]>>np.arange(43,dtype=np.uint64)[:,None])&1).astype(bool)
    ref=None
    for path in (parent,dest/'invsqrt.kmx'):
        c=km.Circuit(path.read_text());s=km.Simulator(len(xs),seed=55443);s.write_across_shots(bs,ini);s.do(c);w=s.read_across_shots(bs)
        ph=[s.read_shot_phase(i)for i in range(len(xs))]
        print(path.parent.name,'cleanup errors',int(np.any(w!=ini,axis=0).sum()),flush=True)
        if ref is None:ref=ph
        else:
            failures=[int(x)for x,a,b in zip(xs,ph,ref)if a!=b];print('phase mismatches',len(failures),failures[:12],flush=True)
            rec=dict(cases=len(xs),cleanup_failures=int(np.any(w!=ini,axis=0).sum()),phase_failures=len(failures),examples=failures[:24]);(dest/'smoke.json').write_text(json.dumps(rec)+'\n')
if __name__=='__main__':
    source=R/'fusion43_cuts/q43_reverse/clifford_retire_joint_native/invsqrt.kmx';dst=HERE/'expanding_first';print(compile(source,dst),flush=True);smoke(source,dst,4096)
