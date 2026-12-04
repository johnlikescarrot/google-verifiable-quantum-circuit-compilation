"""Q43 reversible preconditioning of the real root11 modular numerator."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent;CAM=HERE.parents[1]/'q43_campaign';sys.path.insert(0,str(CAM))
from root11_signedproduct import km, exact_expectation
from root11_port import chart
from root11_validate import product
L=json.loads((CAM.parent/'q43_frontend/root11_loader/q42_c-1/component.json').read_text());C=L['C'];H=L['h'];W=list(range(35,41));E=41;S=42;BIT=1<<43;ops=[];M=61000
def x(k):return f'X q{k}'
def cx(a,b):return f'CX q{a} q{b}'
def ccx(a,b,t):return f'CCX q{a} q{b} q{t}'
def mc(controls,out,clean=True):
 a=list(controls);n=len(a)
 if n==0:return [x(out)]
 if n==1:return [cx(a[0],out)]
 if n==2:return [ccx(*a,out)]
 if n>=4 and clean and S not in a and S!=out:
    return [ccx(a[0],a[1],S)]+mc([S]+a[2:],out,False)+[ccx(a[0],a[1],S)]
 dirty=[k for k in H if k not in a and k!=out][:n-2];assert len(dirty)==n-2
 chain=[ccx(a[0],a[1],dirty[0])]+[ccx(dirty[i-1],a[i+1],dirty[i]) for i in range(1,n-2)]
 gate=ccx(dirty[-1],a[-1],out)
 return chain+[gate]+chain[::-1]+chain[1:]+[gate]+chain[1:][::-1]
def aff_term(forms,out):
 # Solve product of affine literals by reducing the system where each equals 1.
 rows={};valid=True
 for lit in forms:
    eq=lit^BIT
    for k,row in rows.items():
        if eq>>k&1:eq^=row
    mask=eq&(BIT-1)
    if not mask:
        if eq&BIT:return []
        continue
    k=mask.bit_length()-1
    for j,row in list(rows.items()):
        if (row>>k)&1:rows[j]=row^eq
    rows[k]=eq
 prep=[];piv=list(rows)
 for k,eq in rows.items():
    for j in range(43):
        if j!=k and (eq>>j)&1:prep.append(cx(j,k))
    if not (eq&BIT):prep.append(x(k))
 return prep+mc(piv,out)+prep[::-1]
def v(k):return 1<<k
def low(hold,phase=None):
 out=[]
 if phase is None:
    out.append(cx(C[9],hold));out.append(ccx(H[8],C[0],hold))
    for i in range(8):
        a,b=C[8-i],C[7-i];out+=[cx(a,b),ccx(H[i],b,hold),cx(a,b)]
 else:
    out.append(f'Z q{C[9]} if b{phase}')
    out.append(f'CZ q{H[8]} q{C[0]} if b{phase}')
    for i in range(8):
        for a in [C[8-i],C[7-i]]:out.append(f'CZ q{H[i]} q{a} if b{phase}')
 return out
def plus(ctrl,w,down):
 out=[]
 if down:out += [x(k) for k in w]
 for j in reversed(range(len(w))):out+=mc([ctrl]+w[:j],w[j])
 if down:out += [x(k) for k in w]
 return out
def sigma(out):
 # σ = C12 + C11 + N*(C9 + comparator), where N=corrected seed sign.
 z=[cx(C[12],out),cx(C[11],out)];N=v(W[5])
 # Exact on the application's C/address care; no low root bits needed.
 tail=v(L['address'][1])^v(L['address'][3])^v(L['address'][5])^v(C[1])^v(C[4])^v(C[5]);pr=[N]
 z+=aff_term(pr+[v(C[9])^v(C[8])],out)
 for k in reversed(range(3,9)):
    eq=BIT^v(C[k])^v(C[k+3])^(BIT if k==8 else 0);pr.append(eq)
    below=v(C[k-1]) if k>3 else tail
    z+=aff_term(pr+[v(C[k])^below],out)
 return z
def compile_all():
 a=[cx(W[0],E)]+low(E)+plus(E,W,True)+[f'HMR q{E} b{M}']
 b=[cx(W[0],E)]+sigma(E)+[f'Z q{E} if b{M}']+plus(E,W,False)+[f'HMR q{E} b{M+1}',f'Z q{W[0]} if b{M+1}']+low(None,M+1)
 return a,b
def emit():
 a,b=compile_all(); f=(CAM/'root11_product_q43/forward.kmx').read_text();inv=(CAM/'root11_product_q43/inverse.kmx').read_text()
 txt=lambda x:'\n'.join(x)+'\n'
 pre=txt(a);post=txt(b)
 # Force an actual measurement/reset on q35 at the divider boundary to test its release.
 mid='HMR q35 b61003\n'
 return pre,f,mid,inv,post
def test():
 pre,f,mid,inv,post=emit();parts=[km.Circuit(z) for z in (pre,f,mid,inv,post)]
 d=np.load(CAM/'root11_64_chart.npz')
 n=np.r_[np.arange(1<<20,(1<<20)+512),np.random.default_rng(39338).integers(1<<20,1<<22,16384),(1<<22)-1]
 roots,h,_=chart(n);c=d['coefficients'][roots];s=d['seed'][roots];raw=product(c,s,h)
 initial=np.zeros((43,len(n)),bool);wire=[km.q(j) for j in range(43)]
 def wr(data,pins,z):
    for j,k in enumerate(pins):data[k]=(z>>j)&1
 for pins,vals in [(L['C'],c),(L['h'],h),(L['address'],roots>>5),(W,s),(L['k'],np.arange(len(n))%11)]:wr(initial,pins,vals)
 for salt in (818191,66117):
    sm=km.Simulator(len(n),seed=salt);sm.write_across_shots(wire,initial)
    sm.do(parts[0]);ss=initial.copy();wr(ss,W,s-(raw&1));assert np.array_equal(sm.read_across_shots(wire),ss)
    sm.do(parts[1]);ptr=initial.copy();wr(ptr,W+H,raw&~1);assert np.array_equal(sm.read_across_shots(wire),ptr)
    sm.do(parts[2]);sm.do(parts[3]);assert np.array_equal(sm.read_across_shots(wire),ss)
    sm.do(parts[4]);assert np.array_equal(sm.read_across_shots(wire),initial)
    assert sm.read_phase_flipped_across_shots(out=int)==0
 out=HERE/'s_adjust_native';out.mkdir(exist_ok=True)
 result=dict(mutation='generic_precondition_s_minus_low',parent='unadjusted native Q43 product',width=43,shots=2*len(n),normalized_math=3145728,phase_or_cleanup_errors=0,divider_guard_zero=True)
 for nm,z in [('pre',pre),('post',post),('roundtrip',pre+f+mid+inv+post)]:
    (out/f'{nm}.kmx').write_text(z);km.Circuit(z).to_file(str(out/f'{nm}.kmb'),format='kmb')
    result[nm+'_mean_toffoli']=exact_expectation(z)['mean_numeric']['toffoli_like']
 result['sha256']=hashlib.sha256((out/'roundtrip.kmb').read_bytes()).hexdigest();(out/'component.json').write_text(json.dumps(result,indent=2)+'\n')
 print(result,flush=True)
if __name__=='__main__':test()
