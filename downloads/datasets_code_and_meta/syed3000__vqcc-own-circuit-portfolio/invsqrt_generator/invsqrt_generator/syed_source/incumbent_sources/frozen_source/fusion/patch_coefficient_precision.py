# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Whole coefficient-row precision prototype; existing metadata needs new proof.

The initial use is an actual native resource ledger. Old H3/H2 care formulas
are not assumed valid for a changed coefficient table or arithmetic model.
"""
import sys

K=1
TOP_TRANSFER=False


def apply(ctx):
    base=ctx.baseline;ar=base.ar;coef2=sys.modules['variant_patch_patch_coef2_q46'];calls=0

    def disposable(b,source,target,carry,erase):
        a,word,preserve=ar._inputs(source,target,carry,False);assert preserve is None and len(word)>2
        incoming=carry;debts={}
        for index,(aa,bb) in enumerate(zip(a[:-2],word[:-2])):
            frame=ar._compute_carry(b,aa,bb,incoming,preserve=None);ar._sum_keep_carry(b,frame)
            if index==0:erase(incoming)
            else:
                m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[index]=m
            incoming=frame.outgoing
        ar._finish_top(b,a,word,incoming,None)
        m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[len(word)-2]=m
        return ar.CarryDebt(debts,len(word))

    def overflow(b,v,S,D,token):
        sig=v[4];top=D[6];saved=token.saved_bit
        b.cx(sig,saved);b.cx(sig,top);b.x(top);wrap=b.alloc_qubits(1)[0];b.ccx(saved,top,wrap)
        high=D[7:]
        for q in high:b.cx(sig,q)
        def erase(q):b.del_and(saved,top,q);b.free(q)
        token.overflow_debt=disposable(b,[],high,wrap,erase)
        for q in high:b.cx(sig,q)
        b.x(top);b.cx(sig,top);b.cx(sig,saved)

    def operands(S,i):
        shift=4-i;index=shift+K
        return S[index+1:],S[index] if index<len(S) else False

    def forward(b,v,D,H):
        nonlocal calls
        calls+=1;second=calls==2;assert calls<=2
        if second:
            h3,h4,d11=H[3],H[4],D[11]
            m=b.alloc_bits(1)[0];b.hmr(D[12],m);b.free(D[12]);D[12]=None
        S=[v[8]]+list(H);snapshot=b.alloc_qubits(1)[0];b.cx(D[6],snapshot)
        token=ar.DeferredBoundedToken(base.SimpleNamespace(last=5,signed_source=False),snapshot,7,[])
        for i in range(5):
            source,carry=operands(S,i);target=D[K:7]
            for q in target:b.cx(v[i],q)
            debt=ar.forward_add(b,source,target,carry_in=carry);token.row_debts.append(debt)
            for q in target:b.cx(v[i],q)
        if second:
            b.cx(h3,h4);b.ccx(d11,h3,h4);b.push_condition(m);b.z(h4);b.pop_condition();b.free(m)
            D[12]=h4;coef2.STATE['converted']=h4;coef2.STATE['applied']+=1
        overflow(b,v,S,D,token)
        return token

    def inverse(b,v,D,H,token,dirty):
        S=[v[8]]+list(H);entry=b.num_allocated_qubits
        ar._deferred_overflow(b,v[:5],S,D,token,inverse=True)
        if TOP_TRANSFER:
            saved=token.saved_bit;top=D[6];phase=b.alloc_bits(1)[0]
            b.hmr(top,phase);b.cx(saved,top);b.cx(top,saved);b.free(saved);token.saved_bit=None
            for i in reversed(range(5)):
                source,carry=operands(S,i);target=D[K:6];debt=token.row_debts[i]
                assert debt.width==7-K and not debt.consumed
                for q in target:b.cx(v[i],q)
                a=list(source)+[False]*(len(target)-len(source));assert a[-1] is False
                debt.consumed=True;b.x(base.km.array(target));frames=[];incoming=carry
                for position,(aa,bb) in enumerate(zip(a[:-1],target[:-1])):
                    frame=ar._compute_carry(b,aa,bb,incoming,preserve=None)
                    outcome=debt.measurements.pop(position+1,None)
                    if outcome is not None:
                        assert frame.outgoing is not False
                        b.push_condition(outcome);b.z(frame.outgoing);b.pop_condition();b.free(outcome)
                    frames.append(frame);incoming=frame.outgoing
                b.push_condition(phase);ar.phase_quadratic(b,[False,target[-1],incoming],ar.MAJORITY_TRUTH);b.pop_condition()
                b.cx(incoming,target[-1])
                for frame in reversed(frames):ar._erase_carry(b,frame,write_sum=True)
                b.x(base.km.array(target))
                for q in target:b.cx(v[i],q)
                assert not debt.measurements
            ar.repay_saved_bit(b,top,phase)
            assert b.num_allocated_qubits==entry-1
            return
        saved=ar.release_saved_bit(b,token.saved_bit);token.saved_bit=None
        for i in reversed(range(5)):
            source,carry=operands(S,i);target=D[K:7]
            for q in target:b.cx(v[i],q)
            ar.inverse_add(b,source,target,token.row_debts[i],carry_in=carry,dirty_wires=list(dirty)+D[:K])
            for q in target:b.cx(v[i],q)
        ar.repay_saved_bit(b,D[6],saved)
        assert all(d.consumed and not d.measurements for d in token.row_debts)
        assert token.overflow_debt.consumed and not token.overflow_debt.measurements
        assert b.num_allocated_qubits==entry-1
    base.coefficient_forward=forward;base.coefficient_inverse=inverse
