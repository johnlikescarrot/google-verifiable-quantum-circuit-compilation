# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Selected GF4096 multiplication by streaming rank-one tensor terms through masked parities."""
from functools import cache
import kickmix as km

def coordinates(forms):
    span={0:0};basis=[]
    for v in forms:
        if v in span:continue
        bit=1<<len(basis)
        span.update({x^v:y^bit for x,y in list(span.items())});basis.append(v)
    return tuple(basis),span

@cache
def small_groups():
    from field_tensor import multiplication_tensor
    terms=multiplication_tensor()
    assert len(terms)==42
    groups=[]
    for i in range(0,len(terms),6):
        group=terms[i:i+6];basis,coord=coordinates(a for a,b,w in group)
        assert len(basis)==3
        groups.append((basis,tuple((coord[a],b,w) for a,b,w in group)))
    return groups

def load_parity(builder,h,q,mask,dest,close=False):
    from field_tensor import parity_pivot
    v=parity_pivot(builder,q,mask)
    if close:builder.del_and(h,v,dest)
    else:builder.init_and(h,v,dest)
    parity_pivot(builder,q,mask)

def masked_mul_karatsuba64(builder,middle_wire,q1,y2,h2,*,max_helpers:int=11):
    from field_tensor import accumulate_product,multiplication_tensor
    assert max_helpers>=6
    if max_helpers>=12:
        tmp=builder.alloc_qubits(12)
        builder.init_and(middle_wire,q1,tmp)
        accumulate_product(builder,tmp,y2,h2)
        builder.del_and(middle_wire,q1,tmp);builder.free(tmp)
        return
    if max_helpers<=9:
        tmp=builder.alloc_qubits(3)
        for basis,terms in small_groups():
            for bit,mask in enumerate(basis):load_parity(builder,middle_wire,q1,mask,tmp[bit])
            accumulate_product(builder,tmp,y2,h2,terms)
            for bit,mask in reversed(list(enumerate(basis))):load_parity(builder,middle_wire,q1,mask,tmp[bit],True)
        builder.free(tmp)
        return
    permanent=max_helpers-1
    low=(1<<permanent)-1
    tmp=builder.alloc_qubits(max_helpers)
    builder.init_and(middle_wire,q1[:permanent],tmp[:permanent])
    terms=multiplication_tensor()
    for tag in sorted({a>>permanent for a,b,w in terms}):
        if tag:load_parity(builder,middle_wire,q1,tag<<permanent,tmp[-1])
        chunk=[((a&low)|((1<<permanent) if tag else 0),b,w) for a,b,w in terms if a>>permanent==tag]
        accumulate_product(builder,tmp,y2,h2,chunk)
        if tag:load_parity(builder,middle_wire,q1,tag<<permanent,tmp[-1],True)
    builder.del_and(middle_wire,q1[:permanent],tmp[:permanent]);builder.free(tmp)
