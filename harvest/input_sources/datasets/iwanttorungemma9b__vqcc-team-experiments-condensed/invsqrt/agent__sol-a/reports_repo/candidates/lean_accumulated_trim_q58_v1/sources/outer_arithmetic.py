"""Doubled signed outer rows and bounded-space short-word additions.

Missing high addend bits may borrow arbitrary source wires: add the extended
word, then subtract its borrowed high part. Each constituent is an ordinary
exact measured/CDKM adder. This avoids a quadratic multi-control tail.
"""
from functools import lru_cache
from mixed_arithmetic import mixed_add

def _price(n,m,p):
    if n==1:return 0,0
    real=min(m,n-1);prefix=min(p,real);tail=max(0,n-1-m)
    return 2*real-prefix+tail,prefix+tail+int(prefix==0 and real>0)

@lru_cache(None)
def plan(n,m,helpers):
    assert 1<=m<=n and helpers>=0
    best=None
    for filled in range(n-m+1):
        first=[(c,p,e) for p in range(n+1) for c,e in [_price(n,m+filled,p)] if e<=helpers]
        if not first:continue
        c,p,e=min(first)
        second=[(0,0,0)] if not filled else [(c,p,e) for p in range(n-m+1) for c,e in [_price(n-m,filled,p)] if e<=helpers]
        if not second:continue
        d,q,f=min(second);candidate=(c+d,max(e,f),filled,p,q)
        if best is None or candidate<best:best=candidate
    assert best is not None,(n,m,helpers)
    return dict(toffoli=best[0],helpers=best[1],borrowed=best[2],prefix=best[3],correction_prefix=best[4])

def add(b,operand,target,carry_in=None,subtract=False,helpers=4,borrowed=()):
    a,t=list(operand),list(target);n,m=len(t),len(a);choice=plan(n,m,helpers)
    forbidden={q.id for q in a+t}
    if carry_in is not None:forbidden.add(carry_in.id)
    pool=[]
    for q in borrowed:
        if q.id not in forbidden:pool.append(q);forbidden.add(q.id)
    count=choice['borrowed'];assert len(pool)>=count,(n,m,count,len(pool))
    extra=pool[:count]
    if subtract:
        for q in t:b.x(q)
    mixed_add(b,a+extra,t,carry_in,gidney_prefix=choice['prefix'])
    if extra:
        mixed_add(b,extra,t[m:],subtract=True,gidney_prefix=choice['correction_prefix'])
    if subtract:
        for q in t:b.x(q)

def signed_rows(b,derivative,coordinate,doubled_word,inverse=False,helpers=4):
    """T += sum_i (1-2*d_i)*round(2*R/2**(13-i)).

    Starting with T=2*(Y+37504), the result is exactly 2*V+R[12].
    Clearing T[0] with R[12] therefore exposes the public 20-bit V.
    """
    r,d,t=list(derivative),list(coordinate),list(doubled_word)
    order=list(range(14))
    if inverse:order.reverse()
    for i in order:
        sh=13-i
        if sh==0:a,target,carry=r,t[1:],None
        else:a,target,carry=r[sh-1:],t,r[sh-2] if sh>=2 else None
        for q in target:b.cx(d[i],q)
        add(b,a,target,carry,subtract=inverse,helpers=helpers,borrowed=d+r)
        for q in target:b.cx(d[i],q)

def _packed_mask(b,d,g):
    """[s>=2] = g AND (packed_d[0] OR packed_d[1])."""
    v=b.alloc_qubits(1)[0];mask=b.alloc_qubits(1)[0]
    b.x(d[0]);b.x(d[1]);b.init_and(d[0],d[1],v);b.x(v)
    b.x(d[0]);b.x(d[1]);b.init_and(g,v,mask)
    b.x(v);b.x(d[0]);b.x(d[1]);b.del_and(d[0],d[1],v)
    b.x(d[0]);b.x(d[1]);b.free(v)
    return mask

def _release_packed_mask(b,d,g,mask):
    v=b.alloc_qubits(1)[0]
    b.x(d[0]);b.x(d[1]);b.init_and(d[0],d[1],v);b.x(v)
    b.x(d[0]);b.x(d[1]);b.del_and(g,v,mask);b.free(mask)
    b.x(v);b.x(d[0]);b.x(d[1]);b.del_and(d[0],d[1],v)
    b.x(d[0]);b.x(d[1]);b.free(v)

def signed_rows_packed(b,derivative,coordinate,g,doubled_word,inverse=False,max_qubits=60,row_plan=None):
    """Use exact logical coordinates without unpacking all exponent flags."""
    r,d,t=list(derivative),list(coordinate),list(doubled_word)
    order=list(range(14)) if row_plan is None else list(row_plan['order'])
    assert sorted(order)==list(range(14)) and order.index(3)==order.index(2)+1
    widths={} if row_plan is None else {r['row']:r['changed_top'] for r in row_plan['rows']}
    if inverse:order.reverse()
    mask=None
    for i in order:
        if i==(3 if inverse else 2):mask=_packed_mask(b,d,g)
        control=d[i];effect=None
        if i<4:
            condition=g if i<2 else mask
            effect=b.alloc_qubits(1)[0];b.x(condition);b.init_and(d[i],condition,effect);b.x(condition)
            control=effect
        sh=13-i
        top=widths.get(i,len(t))
        if sh==0:a,target,carry=r,t[1:top],None
        else:a,target,carry=r[sh-1:],t[:top],r[sh-2] if sh>=2 else None
        a=a[:len(target)]
        for q in target:b.cx(control,q)
        add(b,a,target,carry,subtract=inverse,helpers=max_qubits-len(b.live),borrowed=d+r)
        for q in target:b.cx(control,q)
        if effect is not None:
            b.x(condition);b.del_and(d[i],condition,effect);b.x(condition);b.free(effect)
        if i==(2 if inverse else 3):_release_packed_mask(b,d,g,mask);mask=None
