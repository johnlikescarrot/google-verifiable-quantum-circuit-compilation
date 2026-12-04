"""Apply a source-derived 161-AND grouped field tensor to short converter borders."""
from functools import cache,reduce
from operator import xor
from itertools import product
import kickmix as km
from batch_dots import join23,field


def xors(words):return reduce(xor,words,0)


def tr8(z):return z^field(z,z,11)^field(field(z,z,11),field(z,z,11),11)


@cache
def dot23():
    # Trace duality identifies the adjoint of multiplication with multiplication.
    def gram(x):
        return sum(tr8(field(x,1<<i,11))<<i for i in range(3))
    inv={gram(x):x for x in range(8)}
    def per(word,n,op):return sum(op((word>>(3*i))&7)<<(3*i) for i in range(n))
    return [(l,per(o,4,gram),per(r,2,lambda v:inv[v])) for l,r,o in join23()]


@cache
def scheme(transpose):
    from field_tensor import multiplication_tensor,symmetric_tensor
    tensor=multiplication_tensor()
    base=symmetric_tensor(3,km.GF2Field(3));raw=dot23() if transpose else join23()
    terms=[]
    for i in range(7):
        chunk=tensor[6*i:6*i+6];rows=[x[0] for x in chunk[:3]]
        inv={xors(base[j][2] for j in range(3) if w>>j&1):w for w in range(8)}
        def evalrow(v):return xors(rows[j] for j in range(3) if v>>j&1)
        def weight(v):return xors(chunk[j][2] for j in range(3) if inv[v]>>j&1)
        def lift(v,n,fn):return sum(fn((v>>(3*j))&7)<<(12*j) for j in range(n))
        for l,r,w in raw:terms.append((lift(l,2,evalrow),lift(r,4 if transpose else 2,evalrow),lift(w,2 if transpose else 4,weight)))
    assert len(terms)==161
    return tuple(terms)

