# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Selective consuming-product row rounding with exact deferred HMR repayment.

Numerical validity of each chosen schedule is a separate full-domain gate.
The approximate product is reversed exactly before the original seed cleanup.
"""
import sys

K_ROWS={}
ROUNDING='nearest'


def apply(ctx):
    base=ctx.baseline;ar=base.product_ar
    seedinv=sys.modules['variant_patch_patch_seedinv']

    def disposable(b,source,target,carry,erase):
        aa,bb,preserve=ar._inputs(source,target,carry,False);assert preserve is None and len(bb)>2
        incoming=carry;debts={}
        for index,(a,q) in enumerate(zip(aa[:-2],bb[:-2])):
            frame=ar._compute_carry(b,a,q,incoming,preserve=None);ar._sum_keep_carry(b,frame)
            if index==0:erase(incoming)
            else:
                outcome=b.alloc_bits(1)[0];b.hmr(incoming,outcome);b.free(incoming);debts[index]=outcome
            incoming=frame.outgoing
        ar._finish_top(b,aa,bb,incoming,None)
        outcome=b.alloc_bits(1)[0];b.hmr(incoming,outcome);b.free(incoming);debts[len(bb)-2]=outcome
        return ar.CarryDebt(debts,len(bb))

    def truncated(source,k):
        if ROUNDING=='nearest':return source[k:],source[k-1]
        if ROUNDING=='floor':return source[k:],False
        raise ValueError('Native product rounding mode unsupported: '+ROUNDING)

    def forward(b,D,seed,h):
        word=list(seed)+list(h);C=[False]+list(D);rows=[];b.x(word[15])
        for i in range(10):
            k=K_ROWS.get(i,0);q=word[6+i];target=word[k:6+i];source=C[9-i:] if i<9 else C
            for t in target:b.cx(q,t)
            if k:
                source,carry=truncated(source,k)
                debt=ar.forward_add(b,source,target,carry_in=carry)
            else:
                carry=base._product_carry(b,C,q,i)
                if i<8:
                    debt=disposable(b,source,target,carry,
                        lambda value,i=i,q=q:base._clear_product_carry(b,C,q,i,value))
                else:
                    debt=ar.forward_add(b,source,target,carry_in=carry)
                    base._clear_product_carry(b,C,q,i,carry)
            rows.append(debt)
            for t in target:b.cx(q,t)
        b.x(word[15]);token=base.ProductToken(rows)
        token._precision_product_k_rows=dict(K_ROWS);token._precision_product_rounding=ROUNDING
        return word,token

    def inverse(b,v,D,word,token,dirty):
        D=list(D);word=list(word);dirty=list(dirty);entry=b.num_allocated_qubits;outcomes={}
        for i in (0,1,3):
            old=v[i];assert isinstance(old,base.km.q) and dirty.count(old)==1
            m=b.alloc_bits(1)[0];b.hmr(old,m);b.free(old);outcomes[i]=m;v[i]=None;dirty.remove(old)
        C=[False]+D;b.x(word[15])
        assert token._precision_product_k_rows==K_ROWS and token._precision_product_rounding==ROUNDING
        for i in reversed(range(10)):
            k=K_ROWS.get(i,0);q=word[6+i];target=word[k:6+i];source=C[9-i:] if i<9 else C;debt=token.rows[i]
            for t in target:b.cx(q,t)
            if k:
                source,carry=truncated(source,k)
                ar.inverse_add(b,source,target,debt,carry_in=carry,dirty_wires=dirty+word[6:]+word[:k])
            else:
                carry=base._product_carry(b,C,q,i)
                def erase(value,i=i,q=q):base._clear_product_carry(b,C,q,i,value)
                def regenerate(i=i,q=q):return base._product_carry(b,C,q,i)
                released=ar.inverse_add(b,source,target,debt,carry_in=carry,
                    dirty_wires=dirty+word[6:],carry_lifecycle=(erase,regenerate) if i<8 else None)
                if not released:base._clear_product_carry(b,C,q,i,carry)
            for t in target:b.cx(q,t)
            assert debt.consumed and not debt.measurements
        b.x(word[15]);assert b.num_allocated_qubits==entry-3
        seedinv.STATE['outcomes']=outcomes
        return word[:6],word[6:]
    base.product_forward=forward;ctx.components['lifecycle'].product_inverse=inverse
