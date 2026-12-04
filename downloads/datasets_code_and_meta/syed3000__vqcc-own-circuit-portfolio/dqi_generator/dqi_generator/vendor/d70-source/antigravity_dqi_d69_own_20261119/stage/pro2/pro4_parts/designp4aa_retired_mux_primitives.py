# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Consume a field product in eleven helpers using a minimum-support tensor contraction."""
from functools import cache
import kickmix as km
from field_tensor import accumulate_product,apply_linear,invert_binary_columns
from projective_carry import power_rows
from tower_inverse import apply_inplace_linear,kernel,rows_from_columns
import low_cached_arithmetic as original


def undo(rows):
    return invert_binary_columns([apply_linear(rows,1<<j) for j in range(len(rows))])


@cache
def program():
    terms=kernel(12)
    for direction in range(1,4096):
        used=[u for u in terms if (u[0]&direction).bit_count()&1]
        if len(used)==12:break
    else:raise ValueError("no twelve-term contraction")
    src_rows=tuple(b for _,b,_ in used)
    weights=tuple(w for _,_,w in used)
    to_out=invert_binary_columns(weights)
    from_out=tuple(rows_from_columns(weights))
    a0=used[0][0]
    word_rows=(a0,*(a^a0 for a,_,_ in used[1:]))
    from_word=undo(word_rows)
    assert apply_linear(from_word,1)==direction
    cols=tuple(apply_linear(from_word,1<<j) for j in range(12))
    other=[]
    for a,b,w in terms:
        if (a&direction).bit_count()&1:continue
        coeff=sum(((a&c).bit_count()&1)<<j for j,c in enumerate(cols))
        assert coeff and not coeff&1
        other.append((coeff>>1,b,apply_linear(to_out,w)))
    assert len(other)==30
    # Certify the complete contraction and residual against the physical field.
    field=km.GF2Field(12)
    for i in range(12):
        for j in range(12):
            x=1<<i;s=1<<j
            v=apply_linear(word_rows,x);ss=apply_linear(src_rows,s)
            t=v&1;out=(v^(4094 if t else 0))&ss
            for a,b,w in other:
                if ((a&(v>>1)).bit_count()&(b&s).bit_count()&1):out^=w
            assert apply_linear(from_out,out)==field.mul(x,s)
    return word_rows,src_rows,undo(src_rows),from_out,tuple(other)


def consume(b,word,s):
    rows,sbasis,uns,field_outputs,tail=program()
    apply_inplace_linear(b,word,rows)
    apply_inplace_linear(b,s,sbasis)
    t=word[0]
    p=b.alloc_qubits(1)
    h=b.alloc_qubits(1)
    b.x(s[:2]);b.init_and(s[0],s[1],h[0]);b.x(h[0])
    b.init_and(t,h[0],p[0])
    b.x(h[0]);b.del_and(s[0],s[1],h[0]);b.x(s[:2])
    b.free(h)
    upper=b.alloc_qubits(10)
    for j,wire in enumerate(upper,2):
        b.cx(t,word[j])
        b.init_and(word[j],s[j],wire)
        b.cx(t,word[j])

    d=b.alloc_bits(12);b.hmr(t,d[0])
    b.ccx(s[0],p[0],t)
    # On s1=0, p is zero or equals the new first output. On s1=1,
    # p contains the old t. One controlled parity produces (old_t+u1)*s1.
    b.cx(t,p[0]);b.cx(t,word[1])
    b.ccx(s[1],word[1],p[0])
    b.cx(t,word[1])
    apply_inplace_linear(b,s,uns)
    obj=km.array([t,p[0],*upper])
    accumulate_product(b,word[1:],s,obj,tail)
    b.hmr(word[1:],d[1:])

    # A nonsingular public transpose gives the original independent mask.
    m=b.alloc_bits(12);b.bit_store(m,False)
    for i,r in enumerate(rows):
        for j in range(12):
            if r>>j&1:b.cx(d[i],m[j])
    b.free(d)
    tmp=km.array([p[0],*upper])
    b.swap(word[1:],tmp);b.free(tmp)
    apply_inplace_linear(b,word,field_outputs)
    return m


def scale_words(builder,words,source,powers=None,defer=False):
    powers=[1]*len(words) if powers is None else powers
    masks=[]
    for word,power in zip(words,powers):
        exponent=power.bit_length()-1
        assert power==1<<exponent
        if exponent:apply_inplace_linear(builder,source,power_rows(power))
        masks.append(consume(builder,word,source))
        if exponent:apply_inplace_linear(builder,source,power_rows(1<<((12-exponent)%12)))
    if defer:return masks
    original.phase_quotients(builder,source,list(zip(words,masks,powers)))
    for mask in masks:builder.free(mask)


def make_scale_words(previous,qubit_cap):
    def dispatch(builder,words,source,powers=None,defer=False):
        real=builder
        while hasattr(real,"builder"):real=real.builder
        if defer and qubit_cap-real.num_allocated_qubits==11:
            return scale_words(builder,words,source,powers,True)
        return previous(builder,words,source,powers,defer)
    return dispatch
