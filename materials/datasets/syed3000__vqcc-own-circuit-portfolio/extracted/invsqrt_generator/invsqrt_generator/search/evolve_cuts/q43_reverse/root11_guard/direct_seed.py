"""Prepare, consume and erase the even-product fitted seed, starting from its sign alone."""
from compile_guard import *
from synth import X,Y,opts
from itertools import product as cartesian
from datetime import datetime, timezone
from collections import Counter

def bitform(wires):
    z=0
    for wire in wires:z^=1<<wire
    return z

def toggle(poly,monom):
    key=tuple(sorted(set(monom)))
    if key in poly:poly.remove(key)
    else:poly.add(key)
def affine_poly(form):
    terms={(k,) for k in range(43) if form>>k&1}
    if form&BIT:terms.add(())
    return terms
def mult(A,B):
    t=set()
    for x,y in cartesian(A,B):toggle(t,x+y)
    return t
def linear(form,w):
    return ([x(w)] if form&BIT else [])+[cx(k,w) for k in range(43) if form>>k&1]
def phase(terms,m):
    out=[]
    for term in sorted(terms):
        names=['NEG','Z','CZ','CCZ'];assert len(term)<4
        out.append(' '.join([names[len(term)],*[f'q{k}' for k in term],'if',f'b{m}']))
    return out

def affine_phase3(a,b,c,m):
    # RREF emits Clifford basis changes, one cubic phase, and an inverse basis change.
    rows={}
    for lit in (a,b,c):
        eq=lit^BIT
        for k,row in rows.items():
            if eq>>k&1:eq ^= row
        mask=eq&(BIT-1)
        if not mask:
            if eq&BIT:return []
            continue
        k=mask.bit_length()-1
        for j,row in list(rows.items()):
            if row>>k&1:rows[j]=row^eq
        rows[k]=eq
    prep=[]
    for k,eq in rows.items():
        prep += [cx(j,k) for j in range(43) if j!=k and eq>>j&1]
        if not eq&BIT:prep += [x(k)]
    return prep+phase({tuple(rows)},m)+prep[::-1]

def comparator(pins,start):
    tail=bitform([L['address'][1],L['address'][3],L['address'][5],C[1],C[4],C[5]])
    gates=[];undo=[]
    for i,k in enumerate(range(3,9)):
        a=v(C[k]);b=v(C[k+3])^(BIT if k==8 else 0);l=BIT^a^b;r=a^tail
        target=pins[i];m=start+i
        gates+=linear(a,target)+aff_term([l,r],target)
        debt=affine_poly(a)^mult(affine_poly(l),affine_poly(r))
        undo.append([f'HMR q{target} b{m}']+phase(debt,m))
        tail=v(target)
    return gates,undo

def fwd_out(o,spec,m):
    ls=[];help=spec['h']
    if help:
        l,r=(bitform(j) for j in help[0]);ls+=aff_term([l,r],42)
    for form in spec['q']['affine']:ls+=linear(bitform(form) if form else BIT,o)
    for a,b in spec['q']['pairs']:ls+=aff_term([bitform(a),bitform(b)],o)
    if help:ls += [f'HMR q42 b{m}']+phase(mult(affine_poly(l),affine_poly(r)),m)
    return ls

def rem_out(spec,m):
    """Expand logical helper appearances, factor the cubic, and pay one conditional CCZ."""
    helper=42;coeff=0;plain=set()
    for form in spec['q']['affine']:
        z=bitform(form) if form else BIT
        if z & v(helper): z^=v(helper);coeff^=BIT
        plain^=affine_poly(z)
    for a,b in spec['q']['pairs']:
        l,r=bitform(a),bitform(b);A,B=bool(l&v(helper)),bool(r&v(helper))
        if A:l^=v(helper)
        if B:r^=v(helper)
        if A:coeff^=r
        if B:coeff^=l
        if A and B:coeff^=BIT
        plain ^= mult(affine_poly(l),affine_poly(r))
    gates=phase(plain,m)
    if coeff:
        (a,b),=spec['h']
        gates+=affine_phase3(bitform(a),bitform(b),coeff,m)
    return gates

def build():
    tab=X.copy();recipes={}
    for w in range(36,40):
        recipes[w]=opts(tab,Y[w],lim=0)[0];tab[w]=Y[w]
    fwd=low(35)
    pins=[36,37,38,39,42,41]
    go,undo=comparator(pins,61500)
    fwd+=go
    for un in undo[-2::-1]:fwd+=un
    for w in range(36,40):fwd+=fwd_out(w,recipes[w],61510+w)
    fwd+=['HMR q41 b61520']
    ret=[]
    for w in (39,38,37,36):
        ret.append(f'HMR q{w} b{61530+w}')
        if w!=36:ret+=rem_out(recipes[w],61530+w)
    go,undo=comparator(pins,61600)
    ret+=go+['Z q41 if b61520']+rem_out(recipes[36],61566)
    for un in reversed(undo):ret+=un
    ret+=['HMR q35 b61610']+low(None,61610)
    return fwd,ret,recipes

def test():
    fwd,ret,recipes=build()
    scripts=['\n'.join(fwd)+'\n',(CAM/'root11_product_q43/forward.kmx').read_text(),'HMR q35 b61003\n',(CAM/'root11_product_q43/inverse.kmx').read_text(),'\n'.join(ret)+'\n']
    parts=[km.Circuit(z) for z in scripts];tbl=np.load(CAM/'root11_64_chart.npz')
    n=np.r_[np.arange(1<<20,(1<<20)+512),np.random.default_rng(39338).integers(1<<20,1<<22,16384),(1<<22)-1]
    roots,h,_=chart(n);c=tbl['coefficients'][roots];s=tbl['seed'][roots];raw=product(c,s,h)
    def wr(data,pins,z):
        for j,k in enumerate(pins):data[k]=(z>>j)&1
    initial=np.zeros((43,len(n)),bool);wire=[km.q(j) for j in range(43)]
    for pins,z in [(L['C'],c),(L['h'],h),(L['address'],roots>>5),([40],s<0),(L['k'],np.arange(len(n))%11)]:wr(initial,pins,z)
    for salt in (818191,66117):
        sm=km.Simulator(len(n),seed=salt);sm.write_across_shots(wire,initial)
        sm.do(parts[0]);ss=initial.copy();wr(ss,W,s-(raw&1));assert np.array_equal(sm.read_across_shots(wire),ss)
        sm.do(parts[1]);ptr=initial.copy();wr(ptr,W+H,raw&~1);assert np.array_equal(sm.read_across_shots(wire),ptr)
        sm.do(parts[2]);sm.do(parts[3]);assert np.array_equal(sm.read_across_shots(wire),ss)
        sm.do(parts[4]);assert np.array_equal(sm.read_across_shots(wire),initial)
        assert sm.read_phase_flipped_across_shots(out=int)==0
    dest=HERE/'direct_seed';dest.mkdir(exist_ok=True);txt=''.join(scripts)
    res=dict(mutation='direct_seed',parent='dfc54f16',width=43,shots=2*len(n),phase_or_cleanup_errors=0,sign_capture_input=True,divider_guard_zero=True,full_rust=False,normalized_math=3145728)
    for nm,z in [('pre',scripts[0]),('post',scripts[-1]),('roundtrip',txt)]:
        prog=km.Circuit(z);(dest/f'{nm}.kmx').write_text(z);prog.to_file(str(dest/f'{nm}.kmb'),format='kmb')
        res[nm+'_mean_toffoli']=exact_expectation(z)['mean_numeric']['toffoli_like']
    res['sha256']=hashlib.sha256((dest/'roundtrip.kmb').read_bytes()).hexdigest()
    (dest/'component.json').write_text(json.dumps(res,indent=2)+'\n');(dest/'recipes.json').write_text(json.dumps(recipes,indent=2)+'\n')
    print(res,flush=True)
    with (HERE/'evolution.jsonl').open('a') as f:f.write(json.dumps(dict(res,UTC=datetime.now(timezone.utc).isoformat()))+'\n')
if __name__=='__main__':test()
