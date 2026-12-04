"""Fit a bounded small guard-bit interpolator; output remains 12 coefficient bits."""
from interpolate import *
from itertools import product
disp=getfun(FROZEN/'fusion64/numeric/coefficient64.py','displacement')
ok=np.load(HERE/'interpolate_lattice.npz')['ok']
def fit(g,F,mod,a_shift=False):
 root=np.arange(64*g,64*g+64);a0=int(A[g]);s0=int(B[g]);scale=2**(F-1)
 # Define the A/S domain exactly; positive numeric 13-bit left shift for F>=1.
 aa=np.arange(max(0,int((a0-6)*scale)),min((1<<(12+F))-1,int((a0+6)*scale))+1)
 sl=np.arange(max(0,int((s0-8)*scale)),min((1<<(6+F))-1,int((s0+8)*scale))+1)
 lo=disp(sl[:,None],root[None,:]);out=[None,None,None];native=seedfull
 for a in aa:
    st=a+lo;dd=2*(st>>F)
    d=dd-D[root];clip=np.clip(d,-4,4)+4
    good=ok[root[None,:],clip].copy()
    good[np.abs(d)>4]=False
    bad0=(~good[:,:,2]).sum(axis=1)
    ba=(~good.any(axis=2)).sum(axis=1)
    bc=(~good).sum(1).min(1)
    for k,arr in enumerate((bad0,bc,ba)):
        j=int(np.lexsort((np.abs(sl-s0*scale),bad0,arr))[0])
        item=(int(arr[j]),int(bad0[j]),float(abs(a-a0*scale)+abs(sl[j]-s0*scale)),int(a),int(sl[j]))
        if out[k] is None or item<out[k]:out[k]=item
 outd={}
 for key,entry in zip(('native_seed','tile_seed','root_seed'),out):
    miss,_,_,a,s=entry;exact=2*(coef(a,s,root,bits=12+F)>>F)
    ideal=2*((a+disp(s,root))>>F)
    if not np.array_equal(exact,ideal):
        print('modular mismatch',g,F,key,flush=True)
        miss=10000
    outd[key]=dict(miss=int(miss),A=a,S=s)
 return outd
if __name__=='__main__':
 for F in (1,2,3,4):
    r=[fit(g,F,None) for g in range(64)];ans={k:[sum(z[k]['miss'] for z in r),sum(z[k]['miss']>0 for z in r)] for k in r[0]}
    print(F,ans,flush=True)
    (HERE/f'interp_guard{F}.json').write_text(json.dumps(dict(F=F,summary=ans,rows=r),indent=1))
