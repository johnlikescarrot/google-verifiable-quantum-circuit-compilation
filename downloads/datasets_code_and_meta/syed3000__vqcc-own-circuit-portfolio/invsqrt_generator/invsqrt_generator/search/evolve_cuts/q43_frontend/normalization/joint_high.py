"""Joint highest-bit restoration uses the input promise x20 XOR x21 = [k=0]."""
from inverse_route import *

def run(parent,tag):
    data=json.loads((H/'selector_gauges.json').read_text());_,_,_,gf=data['best'][0]
    xs,k,n,ss=snap();cards=phys(ss[37396],xs,k,n)[0];sp=Basis();sp.insert(2047,1<<43)
    for w,t in cards:sp.insert(t,1<<w)
    # An available quadratic parity extends the exponent chart to k=0.
    a=sp.express(0x780);b=sp.express(0x700)
    # Discover a pair of parities that produces a representative of class 3.
    keep=[(w,t)for w,t in cards if t];opts=[];ext=fixed_chart()
    for i in range(1,1<<len(keep)):
        aa=reduce(xor,(t for j,(w,t)in enumerate(keep)if i>>j&1),0)
        for idx in range(1,i):
            bb=reduce(xor,(t for j,(w,t)in enumerate(keep)if idx>>j&1),0);tt=aa&bb
            if ext[tt]==3:opts.append((i.bit_count()+idx.bit_count(),aa,bb,tt))
    _,aa,bb,t=min(opts);helper=7;select=9
    pre=fxor(sp.express(aa),13)+fxor(sp.express(bb),16)+['CCX q13 q16 q7'];restore=fxor(sp.express(bb),16)[::-1]+fxor(sp.express(aa),13)[::-1]
    post=['HMR q7 b26000','CZ q13 q16 if b26000']+restore
    sp.insert(t,1<<helper);hm=sp.express(1);Q=XDATA
    trans,g=route();lmask=g[-1][1]
    L=[Q[l][j]for l in range(2)for j in range(10)if lmask>>j&1]
    enc=[f'{t} q{q[i]} q{q[j]}'for q in Q for t,i,j in trans]
    hi0,hi1=Q[0][10],Q[1][10]
    prog=enc.copy();prog+=fxor(hm,select)
    prog += [f'CX q{hi0} q{hi1}',f'HMR q{hi1} b26001','PUSH_CONDITION if b26001',f'Z q{select}']
    for w in L:prog += [f'Z q{w}',f'CZ q{select} q{w}']
    prog+=['POP_CONDITION']
    L0=[Q[0][j]for j in range(10)if lmask>>j&1]
    # c0 XOR= (1-h)*L0. A negated quantum control can use two free X gates.
    coll=[f'CX q{w} q{L0[0]}'for w in L0[1:]]
    prog+=coll+[f'X q{select}',f'CCX q{select} q{L0[0]} q{hi0}',f'X q{select}']+coll[::-1]
    prog += [f'CX q{hi0} q{hi1}',f'CX q{select} q{hi1}']+fxor(hm,select)[::-1]
    for q in Q:
        forward=[]
        for op,a,b,tt in g[:12]:
            ff=fxor(sp.express(tt),select);forward+=ff+[f'{op} q{select} q{q[a]} q{q[b]}']+ff[::-1]
        for gate,tt in zip(gf['gates'],gf['masks']):
            a,b=(8,9)if gate==0 else(9,8);ff=fxor(sp.express(tt),select);forward+=ff+[f'CCX q{select} q{q[a]} q{q[b]}']+ff[::-1]
        a,b=gf['post'];mat=[(a&1)|((b&1)<<1),((a>>1)&1)|(b&2)]
        forward+=[f'{t} q{q[8+j]} q{q[8+k]}'for t,j,k in linear(mat)]
        prog+=forward[::-1]
    prog+=enc[::-1]
    full=parent.read_text().splitlines();start=full.index('CSWAP q19 q4 q10');end=full.index('HMR q23 b1193',start);old=full[start:end];orig=[s for s in old if s.startswith('CX ')]
    full[start:end]=pre+prog+post+orig;out=H/tag;out.mkdir(exist_ok=True);kmx='\n'.join(full)+'\n';(out/'invsqrt.kmx').write_text(kmx);km.Circuit(kmx).to_file(str(out/'invsqrt.kmb'),format='kmb')
    (out/'build.json').write_text(json.dumps(dict(sha=hashlib.sha256((out/'invsqrt.kmb').read_bytes()).hexdigest(),source=hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest(),selector=t,mask_inputs=[aa,bb],old_cost=34,new_cost=sum(x.startswith(('CCX ','CSWAP ','CCZ '))for x in pre+prog+post+orig),sqrt_data_bits=22,cut='free joint top measurement'),indent=1));return out
if __name__=='__main__':
    from check_inverse import check
    parent=H/'crt_early_phase/invsqrt.kmx';o=run(parent,'joint_high_early');r=check(parent,o/'invsqrt.kmx',False);(o/'inverse_smoke.json').write_text(json.dumps(r))
