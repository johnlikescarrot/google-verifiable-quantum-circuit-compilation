"""Complete the CRT normalization inverse on the actual reduced thermometer chart."""
from control_fit import *
from selectors import fixed_chart
from itertools import product,combinations
from functools import reduce
from operator import xor
import kickmix as km,hashlib

def selector_fit():
    codes=allowed_codes();default=[c[0]for c in codes]
    for care in (0x303,0x505,0x606):
        rows=[k for k in range(11)if care>>k&1];rows.sort(key=lambda k:len(codes[k]));last=rows[-1];legal=set(codes[last])
        for choice in product(*(codes[g]for g in rows[:-1])):
            x=reduce(xor,choice,0)
            if x not in legal:continue
            cc=default.copy()
            for g,v in zip(rows[:-1],choice):cc[g]=v
            cc[last]=x
            masks=[sum((cc[k]>>i&1)<<k for k in range(11))for i in range(16)]
            return care,masks
    return None

def fxor(mask,to):
    return [f'CX q{j} q{to}' for j in range(43)if mask>>j&1]+([f'X q{to}'] if mask>>43&1 else [])

def add_inv(parent,tag,fit):
    cfg,small=fit; ext=cfg["external"]; care={1:0x505,2:0x303,3:0x606}[ext];masks=[t[3]for t in route()[1][:12]]+small["masks"]+[cfg["selector"]];xs,k,n,ss=snap();cards=phys(ss[37396],xs,k,n)[0]
    sp=Basis();sp.insert(2047,1<<43)
    for w,v in cards:sp.insert(v,1<<w)
    keep=[(w,v)for w,v in cards if v]
    helper=7;sel=9;flags=[w for w,v in keep]
    opts=[]
    for u in range(1,1<<len(keep)):
      a=reduce(xor,(v for j,(w,v) in enumerate(keep)if u>>j&1),0)
      for v0 in range(1,u):
        b=reduce(xor,(v for j,(w,v) in enumerate(keep)if v0>>j&1),0)
        t=a&b
        if sp.express(t) is not None or (t&care).bit_count()&1:continue
        if not all(sp.express(z) is not None or sp.express(z^t) is not None for z in masks):continue
        opts.append((u.bit_count()+v0.bit_count(),a,b,t))
    _,a,b,t=min(opts)
    predicate_inputs=[a,b]
    aa=sp.express(a);bb=sp.express(b);sp.insert(t,1<<helper)
    # Two spare wires hold Clifford parities from the existing thermometer basis.
    pre=fxor(aa,13)+fxor(bb,16)+[f'CCX q13 q16 q{helper}'];basis_restore=fxor(bb,16)[::-1]+fxor(aa,13)[::-1]
    post=[f'HMR q{helper} b26000','CZ q13 q16 if b26000']+basis_restore
    full=parent.read_text().splitlines();r0=full.index('CSWAP q19 q4 q10');last=next(i for i in range(r0,len(full))if full[i]=='HMR q23 b1193')
    original=full[r0:last];assert sum(s.startswith('CSWAP')for s in original)==34
    assert all(x.startswith(('CX ','CSWAP '))for x in original)
    static=[s for s in original if s.startswith('CX ')];basischeck=Basis()
    for j in range(43):basischeck.insert(1<<j,0)
    # Original free controls must end in the same physical frame.
    prog=[]
    for lane in range(2):
        q=XDATA[lane]
        linear_rows,g=route();C=[f'{t} q{q[i]} q{q[j]}'for t,i,j in linear_rows]
        pv=C.copy()
        def free(mask):
            return [f'CX q{q[j]} q{q[10]}' for j in range(10) if mask>>j&1]
        pv+=free(cfg['f'])
        shift=g[:12]
        for j,gate in enumerate(small['gates']):
            if gate==0:a,b=8,9
            elif gate==1:a,b=9,8
            else:raise NotImplementedError
            shift.append(('CCX',a,b,small['masks'][j]))
        for typ,a,b,tt in shift:
            ff=fxor(sp.express(tt),sel);pv+=ff+[f'{typ} q{sel} q{q[a]} q{q[b]}']+ff[::-1]
        a,b=small['post'];mat=[(a&1)|((b&1)<<1),((a>>1)&1)|(b&2)]
        pv+=[f'{typ} q{q[8+i]} q{q[8+j]}' for typ,i,j in linear(mat)]
        pv+=free(cfg['g'])
        hs=[j for j in range(10) if cfg['h']>>j&1]
        ff=fxor(sp.express(cfg['selector']),sel);collect=[f'CX q{q[j]} q{q[hs[0]]}'for j in hs[1:]]
        pv+=ff+collect+[f'CCX q{sel} q{q[hs[0]]} q{q[10]}']+collect[::-1]+ff[::-1]+C[::-1]
        prog+=pv[::-1]
    full[r0:last]=pre+prog+post+static
    out=H/tag;out.mkdir(exist_ok=True);kmx='\n'.join(full)+'\n';(out/'invsqrt.kmx').write_text(kmx)
    c=km.Circuit(kmx);c.to_file(str(out/'invsqrt.kmb'),format='kmb')
    (out/'build.json').write_text(json.dumps(dict(source=hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest(),sha=hashlib.sha256((out/'invsqrt.kmb').read_bytes()).hexdigest(),selector_masks=masks,additional_AND_inputs=predicate_inputs,additional_AND=t,cost=33,old=34,first=r0+1,last=last),indent=2));return out
if __name__=='__main__':
    _,_,pr,gf=json.loads((H/'selector_gauges.json').read_text())['best'][0]
    dst=add_inv(H/'crt_early_phase/invsqrt.kmx','crt_both_early',(pr,gf));print(dst)
