# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Integer sensitivity of bounded coefficient-row precision, including wrap."""
import numpy as np
from product_precision import product_word,signed_u,high_retirement_valid


def coefficient_lookup(model,k_rows=None,rounding='nearest'):
    v=np.arange(4096,dtype=np.int64);A=np.asarray(model['A'],np.int64)[v>>5];S=np.asarray(model['S'],np.int64)[v>>5]
    low=A&127;k_rows={} if k_rows is None else k_rows
    for i in range(5):
        shift=4-i;sig=(v>>i)&1;source=S>>(shift+1)
        oldcarry=(((S>>shift)&1)*(1-sig)+((S>>(shift-1))&1)*sig) if shift else (1-sig)*(S&1)
        k=int(k_rows.get(i,k_rows.get(str(i),0)));assert 0<=k<7
        carry=oldcarry if not k else ((source>>(k-1))&1) if rounding=='nearest' else 0
        mask=(1<<(7-k))-1
        value=((low>>k)+(1-2*sig)*((source>>k)+carry))&mask
        low=(low&~(mask<<k))|(value<<k)
    sig=(v>>4)&1;wrap=(((A>>6)&1)^sig)*(((low>>6)&1)^sig^1)
    high=((A>>7)+(1-2*sig)*wrap)&63
    return (high<<7)|low


def product_for_coefficient(v,h,D):
    C=D*2;rootclass=(v*(v+1)//2)&7;seed=-np.ones(len(v),dtype=np.int64)
    for i in range(3):seed+=(2*((rootclass>>i)&1)-1)*((C+(1<<(11-i)))>>(12-i))
    word=product_word(D,seed,h)
    return signed_u(word),high_retirement_valid(word),seed
