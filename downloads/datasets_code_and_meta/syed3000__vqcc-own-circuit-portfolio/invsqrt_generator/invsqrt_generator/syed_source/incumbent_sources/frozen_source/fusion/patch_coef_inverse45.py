# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Use a two-bit boundary in low6 inverse, saving one clean carry for +0.5/row."""

def apply(ctx):
    module=ctx.components['coefficient'];original=module.inverse_low6
    def inverse_low6(b,source,target,debt,*,carry_in,top_outcome,ar,omit_wrap=False):
        if b.max_qubits-b.num_allocated_qubits>=5:
            return original(b,source,target,debt,carry_in=carry_in,top_outcome=top_outcome,ar=ar,omit_wrap=omit_wrap)
        assert b.max_qubits-b.num_allocated_qubits>=4
        word=list(target);a=list(source)+[False]*(6-len(source));entry=b.num_allocated_qubits
        assert len(word)==6 and a[-1] is False and debt.width==7 and not debt.consumed
        assert set(debt.measurements)=={1,2,3,4,5}
        debt.consumed=True;b.x(ar.km.array(word))
        def frame(i,carry):
            f=ar._compute_carry(b,a[i],word[i],carry,preserve=None)
            m=debt.measurements.pop(i+1)
            b.push_condition(m);b.z(f.outgoing);b.pop_condition();b.free(m)
            return f
        f0=frame(0,carry_in);f1=frame(1,f0.outgoing)
        boundary=f1.outgoing
        ar._sum_keep_carry(b,f1);ar._erase_carry(b,f0,write_sum=True)
        frames=[];carry=boundary
        for i in range(2,5):
            f=frame(i,carry);frames.append(f);carry=f.outgoing
        if not omit_wrap:
            b.push_condition(top_outcome)
            ar.phase_quadratic(b,[False,word[5],carry],ar.MAJORITY_TRUTH)
            b.pop_condition()
        b.cx(carry,word[5])
        for f in reversed(frames):ar._erase_carry(b,f,write_sum=True)
        m=b.alloc_bits(1)[0];b.hmr(boundary,m);b.free(boundary)
        b.push_condition(m)
        ar._phase_borrow(b,a[:2],word[:2],carry_in,preserve=None)
        b.pop_condition();b.free(m)
        b.x(ar.km.array(word))
        assert not debt.measurements and b.num_allocated_qubits==entry
    module.inverse_low6=inverse_low6
