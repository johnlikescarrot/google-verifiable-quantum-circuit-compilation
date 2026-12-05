"""Early high-word phasing, folded carry and clean input borrowing.
SPDX-License-Identifier: Apache-2.0
Memory schedule and folded adder adapted from the user's attached
quantum-circuits-signed-digit-memory.ipynb, credited there to Artem1410's work.
The underlying signed-digit arithmetic is credited to Sumit Chongder.
This version permits independently calibrated coefficient precisions and layouts.
"""
from compact_horner import *
def folded_gadd(b,a,t,cin=None,sub=False,borrowed=()):
    a,t=list(a),list(t)
    o,n=len(a),len(t)
    assert o<=n and n>=1
    if sub:
        for q in t:b.x(q)
    if n==1:
        if o:b.cx(a[0],t[0])
        if cin is not None:b.cx(cin,t[0])
        if sub:
            for q in t:b.x(q)
        return
    borrowed=list(borrowed)[:max(0,n-2)]
    count=max(0,n-2-len(borrowed))
    allocated=b.alloc_qubits(count) if count else []
    c=borrowed+list(allocated)
    def C(i):return cin if i==0 else c[i-1]
    for i in range(n-2):
        if i==0 and cin is None:
            if o:b.init_and(a[0],t[0],C(1))
        elif i<o:
            b.cx(C(i),a[i]);b.cx(C(i),t[i])
            b.init_and(a[i],t[i],C(i+1));b.cx(C(i),C(i+1))
        else:
            b.init_and(C(i),t[i],C(i+1))
    i=n-2
    carry=C(i)
    if carry is None:
        if i<o:
            b.ccx(a[i],t[i],t[-1]);b.cx(a[i],t[i])
    elif i<o:
        b.cx(carry,a[i]);b.cx(carry,t[i])
        b.ccx(a[i],t[i],t[-1]);b.cx(carry,t[-1])
        b.cx(carry,a[i]);b.cx(a[i],t[i])
    else:
        b.ccx(carry,t[i],t[-1]);b.cx(carry,t[i])
    if n-1<o:b.cx(a[n-1],t[n-1])
    for i in reversed(range(n-2)):
        if i==0 and cin is None:
            if o:b.del_and(a[0],t[0],C(1));b.cx(a[0],t[0])
        elif i<o:
            b.cx(C(i),C(i+1));b.del_and(a[i],t[i],C(i+1))
            b.cx(C(i),a[i]);b.cx(a[i],t[i])
        else:
            b.del_and(C(i),t[i],C(i+1));b.cx(C(i),t[i])
    if count:b.free(allocated)
    if sub:
        for q in t:b.x(q)


def truth_table_check(max_width=6,borrowed_count=0):
    class Bits:
        def __init__(self):self.v=[]
        def alloc_qubits(self,n):
            ids=list(range(len(self.v),len(self.v)+n));self.v.extend([0]*n);return ids
        def x(self,q):self.v[q]^=1
        def cx(self,a,t):self.v[t]^=self.v[a]
        def ccx(self,a,b,t):self.v[t]^=self.v[a]&self.v[b]
        def init_and(self,a,b,t):
            assert self.v[t]==0
            self.v[t]=self.v[a]&self.v[b]
        def del_and(self,a,b,t):
            assert self.v[t]==(self.v[a]&self.v[b])
            self.v[t]=0
        def free(self,reg):assert not any(self.v[q] for q in reg)
        def put(self,reg,value):
            for i,q in enumerate(reg):self.v[q]=(value >> i)&1
        def read(self,reg):return sum(self.v[q] << i for i,q in enumerate(reg))
    count=0
    for n in range(1,max_width+1):
        for m in range(n+1):
            for a in range(1 << m):
                for value in range(1 << n):
                    for cin_value in (None,0,1):
                        for sub in (False,True):
                            b=Bits();areg=b.alloc_qubits(m);target=b.alloc_qubits(n)
                            cin=b.alloc_qubits(1)[0] if cin_value is not None else None
                            if cin is not None:b.v[cin]=cin_value
                            b.put(areg,a);b.put(target,value)
                            borrowed=b.alloc_qubits(borrowed_count)
                            folded_gadd(b,areg,target,cin,sub,borrowed=borrowed)
                            delta=a+(cin_value or 0)
                            expected=(value-delta if sub else value+delta) % (1 << n)
                            assert b.read(target)==expected,(n,m,a,value,cin_value,sub)
                            assert b.read(areg)==a
                            assert cin is None or b.v[cin]==cin_value
                            assert not any(b.v[q] for q in borrowed)
                            count+=1
    return count


def build_split_circuit(cfg,tabs,lay,adder=None,borrow_top=False):
    if adder is None:adder=gadd
    w2,w1,LB,S,whi=cfg.w2,lay['w1'],lay['LB'],lay['S'],lay['whi']
    b=km.CircuitBuilder()
    x=b.create_quantum_register(W,name='x')
    flags=b.alloc_qubits(5)
    normalize(b,x,flags)
    # Every promised positive input normalizes to x[21]=1. The arithmetic
    # address uses x[14:21] and delta x[:14], so this wire is idle in the core.
    if borrow_top:
        b.x(x[-1])
        raw_adder=adder
        def adder(builder,a,t,cin=None,sub=False):
            return raw_adder(builder,a,t,cin,sub,borrowed=(x[-1],))
    c2=b.alloc_qubits(w2)
    R=b.alloc_qubits(w1)
    Lr=b.alloc_qubits(LB)
    Yh=b.alloc_qubits(whi)
    remaining=km.array(list(Lr)+list(R)+list(c2))
    target=km.array(list(remaining)+list(Yh))
    table=[0]*256
    rest_table=[0]*256
    high_table=[0]*256
    for (e,a),(K2,K1,K0) in tabs.items():
        idx=a+128*e
        rest_table[idx]=lay['lo'][(e,a)] | (K1 << LB) | (K2 << (LB+w1))
        high_table[idx]=lay['hi'][(e,a)]
        table[idx]=rest_table[idx] | (high_table[idx] << (LB+w1+w2))
    address=km.array(list(x[14:21])+[flags[0]])
    delta=x[:DB]
    def rrows(inverse):
        seq=cfg.rrow_list()
        if inverse:seq=list(reversed(seq))
        for i in seq:
            sh=cfg.sh2[i]
            if sh>=0:off=c2[sh:w2];t=R[:w1];cin=c2[sh-1] if sh>=1 else None
            else:off=c2[:w2];t=R[-sh:w1];cin=None
            b.cx(delta[i],t);adder(b,off,t,cin,sub=inverse);b.cx(delta[i],t)
    def yrows(inverse):
        seq=list(reversed(range(DB)))
        if inverse:seq.reverse()
        for i in seq:
            sh=cfg.sh1[i]
            assert 0<=sh<w1
            cin=R[sh-1] if sh>=1 else None
            b.cx(delta[i],Lr);adder(b,R[sh:w1],Lr,cin,sub=inverse);b.cx(delta[i],Lr)
    def phase(reg,base_bit):
        ext=b.alloc_qubits(10)
        word=km.array(list(reg)+list(ext))
        shift_stages(b,flags,word,len(reg),False)
        for j in range(len(word)):
            exponent=base_bit+j-cfg.fy-10
            if exponent<0:b.z_pow(word[j],Fraction(2)**(exponent+1))
        shift_stages(b,flags,word,len(reg),True)
        b.free(ext)
    b.init_lookup(table=table,address=address,target=target)
    phase(Yh,S)
    b.del_lookup(table=high_table,address=address,target=Yh)
    b.free(Yh)
    rrows(False)
    yrows(False)
    phase(Lr[cfg.gy:LB],cfg.gy)
    yrows(True)
    rrows(True)
    b.del_lookup(table=rest_table,address=address,target=remaining)
    b.free(remaining)
    if borrow_top:b.x(x[-1])
    unnormalize(b,x,flags)
    b.free(flags)
    return b.finish_circuit()

