# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Independent integer model of consuming product row truncations."""
import numpy as np


def product_word(D,seed,h,k_rows=None,rounding='nearest'):
    """Return all16 product bits; caller separately checks high-bit retirement."""
    C=np.asarray(D,dtype=np.int64)*2;seed=np.asarray(seed,dtype=np.int64);h=np.asarray(h,dtype=np.int64)
    word=(seed&63)|((h&1023)<<6);word^=1<<15
    k_rows={} if k_rows is None else k_rows
    for i in range(10):
        q=(word>>(6+i))&1;shift=8-i;source=C>>(9-i) if i<9 else C;parity=(C>>8)&1
        if shift>0:
            upper=(C>>shift)&1;lower=(C>>(shift-1))&1;oldcarry=((lower^upper)*(q^parity^1))^upper
        elif shift==0:oldcarry=0
        else:oldcarry=q^parity^1
        k=int(k_rows.get(i,k_rows.get(str(i),0)))
        assert 0<=k<6+i
        if not k:carry=oldcarry
        elif rounding=='nearest':carry=(source>>(k-1))&1
        elif rounding=='floor':carry=0
        elif rounding=='exact_nearest':carry=((source+oldcarry+(1<<(k-1)))>>k)-(source>>k)
        elif rounding=='oldcarry':carry=oldcarry
        else:raise ValueError(rounding)
        mask=(1<<(6+i-k))-1
        value=((word>>k)+(1-2*q)*((source>>k)+carry))&mask
        word=(word&~(mask<<k))|(value<<k)
    word^=1<<15
    return word


def signed_u(word):
    return ((word+16384)&32767)-16384


def high_retirement_valid(word):
    return (((word>>15)^(word>>14))&1)==1
