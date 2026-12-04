# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Release owned feed carries after the first sum, reducing forward peak by one."""

def apply(ctx):
    d=ctx.old.divider
    kernel=d.forward_add.__globals__

    def disposable(b,source,target,carry,erase):
        a,word,preserve=kernel['_inputs'](source,target,carry,False)
        width=len(word);debts={};released=False
        assert width>2 and preserve is None
        incoming=carry
        for index,(aa,bb) in enumerate(zip(a[:-2],word[:-2])):
            frame=kernel['_compute_carry'](b,aa,bb,incoming,preserve=None)
            kernel['_sum_keep_carry'](b,frame)
            if index==0:
                assert frame.incoming==carry and frame.outgoing is not False
                erase(carry);released=True
            else:
                outcome=b.alloc_bits(1)[0];b.hmr(incoming,outcome);b.free(incoming);debts[index]=outcome
            incoming=frame.outgoing
        kernel['_finish_top'](b,a,word,incoming,None)
        outcome=b.alloc_bits(1)[0];b.hmr(incoming,outcome);b.free(incoming);debts[width-2]=outcome
        return kernel['CarryDebt'](debts,width),released

    def compute(b,v12,P15,flags4):
        v=list(v12);P=list(P15);flags=list(flags4)
        assert len(set(v+P+flags))==31 and b.num_allocated_qubits==31
        u=list(b.alloc_qubits(14));initial_u=tuple(u)
        P=d.initialize_u12(b,v,P,u)
        token=d.DividerToken(v,P,flags,u,initial_u)
        assert b.num_allocated_qubits==43
        for j in range(12,36):
            u=token.u
            if j<=24:
                prev=token.P[24-j];cur=token.P[23-j] if j<24 else None
                sign=u[-1];target=u[:-1]
                carry=d._feed_carry(b,v,prev,cur,sign)
                d._frame(b,sign,target)
                debt,released=disposable(b,v[1:],target,carry,
                    lambda q:d._feed_erase(b,q,v,prev,cur,sign))
                assert released
                d._leading_offset(b,target);d._frame(b,sign,target)
                b.cx(v[0],prev);b.cx(sign,prev)
                if cur is not None:b.cx(cur,prev)
                token.u=[prev]+target;token.history[j]=sign;token.P[24-j]=None;k=0
            else:
                k=j-26 if j>=28 else 0
                u=[u[-1]]+u[:-1];sign=u[0];target=u[k+1:]
                d._frame(b,sign,target)
                debt=d.forward_add(b,v[k+1:],target,carry_in=v[k])
                d._leading_offset(b,target);d._frame(b,sign,target)
                b.cx(v[0],u[0]);token.u=u
            token.rows.append((j,k,debt))
            assert b.num_allocated_qubits==43
        assert sorted(token.history)==list(range(12,25)) and all(q is None for q in token.P)
        return token
    d.compute_divider=compute
