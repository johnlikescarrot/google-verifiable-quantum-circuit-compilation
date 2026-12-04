# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Three-row14/13/12 dirty-top cascade with fully paid early coupled phase.

The root-owned phase helper is imported only when its exact path is supplied.
All source owners, old CarryDebt records, and new HMR outcomes stay explicit.
"""
from fractions import Fraction
from pathlib import Path
import hashlib,importlib.util,json,os,sys
from row12_dirty_top import initial_plan
NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'

def inverse_prefixes(d,b,source,target,debt,carry,dirty,lifecycle,sizes,terminal):
    import paired_arithmetic as pa
    from fusion.arithmetic import _phase_borrow
    a,target,preserve=pa._inputs(source,target,carry,False);assert preserve is None
    assert debt.width==13 and not debt.consumed and sorted(debt.measurements)==list(range(1,12))
    debt.consumed=True;b.x(d.array(target));boundaries=[];start=0;incoming=carry
    for number,length in enumerate(sizes):
        aa=a[start:start+length];bb=target[start:start+length]
        if number==len(sizes)-1:terminal(aa,bb,incoming,start,boundaries)
        else:
            outgoing=pa._segment_repay(b,aa,bb,incoming,retain_outgoing=True,preserve=None,start=start,debt=debt)
            recorded=incoming
            if number==0:lifecycle[0](carry);recorded=None
            boundaries.append((aa,bb,recorded,outgoing));incoming=outgoing
        start+=length
    for aa,bb,incoming,outgoing in reversed(boundaries):
        outcome=b.alloc_bits(1)[0];b.hmr(outgoing,outcome);b.free(outgoing)
        b.push_condition(outcome);recreated=incoming is None
        if recreated:incoming=lifecycle[1]()
        _phase_borrow(b,aa,bb,incoming)
        if recreated:lifecycle[0](incoming)
        b.pop_condition();b.free(outcome)
    b.x(d.array(target));assert not debt.measurements

def cleanup_missing_two(d,b,v,P,u):
    assert len(u)==14 and u[11]is None and u[12]is None and b.num_allocated_qubits==40
    P=list(P);P[13],P[14]=list(b.alloc_qubits(2))
    variables=[v[0],v[1],P[12],u[0],u[1]]
    d.cb.emit_xor(b,variables,P[13],d.P13);d.cb.emit_xor(b,variables,P[14],d.P14)
    outcome=b.alloc_bits(1)[0];b.hmr(u[13],outcome);b.free(u[13])
    b.push_condition(outcome);b.z(v[11])
    h11=b.alloc_qubits(1)[0];p11=initial_plan(d,11);d.cb.emit_xor(b,list(v)+[u[10]],h11,p11)
    h12=b.alloc_qubits(1)[0];p12=initial_plan(d,12);d.cb.emit_xor(b,list(v)+[h11],h12,p12)
    b.cz(v[10],h12)
    d._erase(b,h12,list(v)+[h11],p12);d._erase(b,h11,list(v)+[u[10]],p11)
    b.pop_condition();b.free(outcome)
    for i in reversed(range(4,11)):d._erase(b,u[i],list(v)+[u[i-1]],initial_plan(d,i))
    for i in reversed(range(4)):
        item=d.LOCAL['low_cleanup'][i];env={f'v{j}':v[j]for j in range(i+1)}
        env.update(p12=P[12],p13=P[13],p14=P[14]);env.update({f'u{j}':u[j]for j in range(i)})
        d._erase(b,u[i],[env[name]for name in item['inputs']],d.plan_from_json(item['plan']))
    assert b.num_allocated_qubits==30 and P[0]is None
    return P

def apply(ctx):
    from branch_prover import generated_text
    from fourier_resource_expectation import exact_expectation
    from dirty_terminal import terminal_add
    from fusion.compiler import phase_quadratic,MAJORITY_TRUTH
    d=ctx.old.divider;hret=sys.modules['variant_patch_precision_hret'];precision=sys.modules['variant_patch_patch_divider_precision']
    helper_path=Path(os.environ['JOINT_DIRTY_PHASE_HELPER'])
    assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='1f29eea84f5bf07c588ea199968a3be64f5fc2f829ff6005d004f68102a123ed'
    spec=importlib.util.spec_from_file_location('root_owned_joint_dirty_phase_helper',helper_path);phase=importlib.util.module_from_spec(spec);spec.loader.exec_module(phase)
    coupled_path=Path(os.environ['ROW14_COUPLED_PHASE_HELPER'])
    assert hashlib.sha256(coupled_path.read_bytes()).hexdigest()==os.environ['ROW14_COUPLED_PHASE_SHA256']
    spec=importlib.util.spec_from_file_location('cleanup_owned_row14_coupled_phase',coupled_path);coupled=importlib.util.module_from_spec(spec);spec.loader.exec_module(coupled)
    ledger={}
    def snap(b):
        text=generated_text(b.finish_circuit())
        return dict(owners=b.num_allocated_qubits,instructions=len(text.splitlines()),mean=exact_expectation(text)['mean'])
    def delta(before,after):return{k:str(Fraction(after['mean'][k])-Fraction(v))for k,v in before['mean'].items()}
    def row14(b,token,debt):
        before=snap(b);assert before['owners']==40
        v=token.v;u=token.u;low=u[0];target=u[1:];sign=token.history[14];cur=token.P[9]
        carry=d._feed_carry(b,v,low,cur,sign);d._frame(b,sign,target);d._leading_offset(b,target,inverse=True)
        r=b.alloc_bits(1)[0];b.hmr(target[-1],r);b.free(target[-1]);retained=target[:-1]
        def terminal(aa,bb,incoming,start,boundaries):
            assert aa==[False] and len(bb)==1 and start==11 and b.num_allocated_qubits==44
            terminal_add(b,aa,bb,incoming,dirty=d._dirty(token),debt=debt,start=start,overflow_phase=r)
        inverse_prefixes(d,b,v[1:],retained,debt,carry,d._dirty(token),
            (lambda value:d._feed_erase(b,value,v,low,cur,sign),lambda:d._feed_carry(b,v,low,cur,sign)),[4,3,2,1,1,1],terminal)
        d._frame(b,sign,retained)
        b.z(r);b.push_condition(r);b.z(sign);b.pop_condition()
        b.cx(cur,low);b.cx(sign,low);b.cx(v[0],low)
        token.P[10]=low;token.u=retained+[None,sign];del token.history[14]
        initial=list(token.initial_u);initial[10]=None;token.initial_u=tuple(initial);token._joint14_top=r
        after=snap(b);change=delta(before,after)
        assert change==dict(toffoli_like='31/2',T='0',generic_rotations='0'),change
        ledger.update(row14_before=before,row14_after=after,row14_delta=change)
    def row13(b,token,debt):
        before=snap(b);assert before['owners']==40
        v=token.v;u=token.u;assert u[12]is None
        low=u[0];retained=u[1:12];sign=token.history[13];cur=token.P[10];r=token._joint14_top
        carry=d._feed_carry(b,v,low,cur,sign)
        outcome=b.alloc_bits(1)[0];b.hmr(u[13],outcome);b.free(u[13]);d._frame(b,sign,retained)
        def terminal(aa,bb,incoming,start,boundaries):
            from fusion.arithmetic import _phase_borrow
            assert len(aa)==len(bb)==2 and start==9 and b.num_allocated_qubits==43
            a0,q0,c0=aa[0],bb[0],incoming
            b.cx(a0,q0);b.cx(a0,c0);b.ccx(q0,c0,a0)
            old10=debt.measurements.pop(10);b.push_condition(old10);b.z(a0);b.pop_condition();b.free(old10)
            a,q,c=aa[1],bb[1],a0
            # Dirty a0 is exactly C10 here: old debt11 and r phase K for free.
            old11=debt.measurements.pop(11)
            for bit in(old11,r):
                b.push_condition(bit);phase_quadratic(b,[a,q,c],MAJORITY_TRUTH);b.pop_condition()
            b.free(old11)
            bank=b.alloc_qubits(1)[0]
            b.push_condition(outcome)
            b.cx(c,a);b.cx(c,q);b.ccx(a,q,bank);b.cx(c,bank);b.cx(c,q);b.cx(c,a)
            b.pop_condition()
            b.cx(a,q);b.cx(c,q)
            b.ccx(q0,c0,a0);b.cx(a0,c0);b.cx(c0,q0)
            # The restored roots and the final sums now expose the helper chart.
            for q in bb:b.cx(sign,q)
            b.push_condition(outcome);b.z(sign);b.cz(sign,bank)
            coupled.emit_phase(b,v,bb[0],bb[1],sign,bank)
            b.pop_condition()
            for q in bb:b.cx(sign,q)
            m=b.alloc_bits(1)[0];b.hmr(bank,m);b.free(bank)
            b.push_condition(outcome);b.push_condition(m);_phase_borrow(b,aa,bb,incoming);b.pop_condition();b.pop_condition();b.free(m)
        inverse_prefixes(d,b,v[1:],retained,debt,carry,d._dirty(token),
            (lambda value:d._feed_erase(b,value,v,low,cur,sign),lambda:d._feed_carry(b,v,low,cur,sign)),[3,3,2,1,2],terminal)
        d._frame(b,sign,retained);b.z(r);b.z(outcome)
        b.cx(cur,low);b.cx(sign,low);b.cx(v[0],low)
        token.P[11]=low;token.u=retained+[None,None,sign];del token.history[13]
        initial=list(token.initial_u);initial[11]=None;token.initial_u=tuple(initial)
        b.cx(outcome,r);token._joint13_low=r;token._joint13_top=outcome;del token._joint14_top
        after=snap(b);change=delta(before,after)
        assert change==dict(toffoli_like='67/4',T='0',generic_rotations='0'),change
        ledger.update(row13_before=before,row13_after=after,row13_delta=change)
    def row12(b,token,debt):
        before=snap(b);assert before['owners']==40
        v=token.v;u=token.u;assert u[11]is None and u[12]is None
        low=u[0];retained=u[1:11];sign=token.history[12];cur=token.P[11];mA=token._joint13_top
        carry=d._feed_carry(b,v,low,cur,sign)
        mB=b.alloc_bits(1)[0];b.hmr(u[13],mB);b.free(u[13])
        mC=token._joint13_low;del token._joint13_low
        d._frame(b,sign,retained)
        recovered10=[]
        def majority(a,q,c,target):
            b.cx(c,a);b.cx(c,q);b.ccx(a,q,target);b.cx(c,target);b.cx(c,q);b.cx(c,a)
        def terminal(aa,bb,incoming,start,boundaries):
            from fusion.arithmetic import _phase_borrow
            assert len(aa)==len(bb)==1 and start==9 and aa[0]is v[10]
            assert b.num_allocated_qubits==42 and len(boundaries)==3
            a,q,c=aa[0],bb[0],incoming
            old10=debt.measurements.pop(10)
            for outcome in(old10,mC):
                b.push_condition(outcome);phase_quadratic(b,[a,q,c],MAJORITY_TRUTH);b.pop_condition()
            b.free(old10)
            parity=debt.measurements.pop(11);b.cx(mA,parity)
            bank=b.alloc_qubits(1)[0]
            b.push_condition(mB);majority(a,q,c,bank);b.pop_condition()
            b.cx(a,q);b.cx(c,q)
            # The final target is now s XOR I9. Reconstruct raw I10 at peak44.
            b.cx(sign,bb[-1])
            i10=b.alloc_qubits(1)[0];d.cb.emit_xor(b,list(v)+[bb[-1]],i10,initial_plan(d,10));recovered10.append(i10)
            # q AND NOT mB uses one parity CCZ; no C10 value is banked for it.
            b.cx(sign,bb[-1]);b.x(mB);b.push_condition(mB);b.push_condition(parity)
            phase.phase_carry11_from_final_sum(b,a,bb[-1],c,v[11],i10,sign)
            b.pop_condition();b.pop_condition();b.x(mB);b.cx(sign,bb[-1])
            # Retire the last prefix carry C9 now; its own length1 phase is free.
            prev_a,prev_b,prev_in,prev_out=boundaries.pop()
            assert len(prev_a)==len(prev_b)==1 and prev_out==c and prev_a[0]is v[9]
            m9=b.alloc_bits(1)[0];b.hmr(c,m9);b.free(c)
            b.push_condition(m9);_phase_borrow(b,prev_a,prev_b,prev_in);b.pop_condition();b.free(m9)
            # All new measured-data phases use raw I10 and original roots.
            for outcome in(mA,mB):d.cb.emit_phase(b,list(v)+[i10],outcome,initial_plan(d,11))
            b.push_condition(mC);b.z(i10);b.z(v[11]);b.pop_condition()
            # Explicit mB cancels the main helper's omitted constant1.
            b.z(mA);b.push_condition(mB);b.z(sign)
            b.x(i10);b.cx(sign,i10);b.push_condition(parity)
            phase_quadratic(b,[v[11],i10,bank],MAJORITY_TRUTH)
            b.pop_condition();b.cx(sign,i10);b.x(i10)
            phase.phase_main_with_carry10(b,v,i10,sign,bank)
            b.pop_condition()
            measurement=b.alloc_bits(1)[0];b.hmr(bank,measurement);b.free(bank)
            b.push_condition(mB);b.push_condition(measurement)
            # Restore C9 only in the bank-erasure branch: one AND atprobability1/4.
            restored9=b.alloc_qubits(1)[0];b.x(prev_b[0]);majority(prev_a[0],prev_b[0],prev_in,restored9)
            b.x(bb[0]);b.cx(sign,bb[0]);phase_quadratic(b,[a,bb[0],restored9],MAJORITY_TRUTH);b.cx(sign,bb[0]);b.x(bb[0])
            cleanup9=b.alloc_bits(1)[0];b.hmr(restored9,cleanup9);b.free(restored9)
            b.push_condition(cleanup9);phase_quadratic(b,[prev_a[0],prev_b[0],prev_in],MAJORITY_TRUTH);b.pop_condition();b.free(cleanup9)
            b.x(prev_b[0])
            b.pop_condition();b.pop_condition();b.free(measurement)
            b.free(parity)
            b.cx(sign,bb[0])
        inverse_prefixes(d,b,v[1:],retained,debt,carry,d._dirty(token),
            (lambda value:d._feed_erase(b,value,v,low,cur,sign),lambda:d._feed_carry(b,v,low,cur,sign)),[4,4,1,1],terminal)
        d._frame(b,sign,retained);b.free(mA);b.free(mB);b.free(mC);del token._joint13_top
        b.cx(cur,low);b.cx(sign,low);b.cx(v[0],low)
        assert len(recovered10)==1
        token.P[12]=low;token.u=retained+recovered10+[None,None,sign];del token.history[12]
        initial=list(token.initial_u);initial[10]=recovered10[0];initial[12]=None;token.initial_u=tuple(initial)
        after=snap(b);change=delta(before,after)
        assert change==dict(toffoli_like='33/2',T='0',generic_rotations='0'),change
        ledger.update(row12_before=before,row12_after=after,row12_delta=change)
    def cleanup(b,token):
        assert token.half_zero_feed and b.max_qubits==44 and b.num_allocated_qubits==43
        assert not token.consumed and len(token.rows)==24
        token.consumed=True;v=token.v;old=token.history.pop(12);following=token.history[13]
        outcome=b.alloc_bits(1)[0];b.hmr(old,outcome);b.free(old)
        b.push_condition(outcome);b.z(v[11]);b.z(v[10]);b.cz(v[10],following);b.pop_condition();b.free(outcome)
        outcomes={}
        for j in hret.RETIRE:
            q=token.history.pop(j);m=b.alloc_bits(1)[0];b.hmr(q,m);b.free(q);outcomes[j]=m
        retired24=token.history.pop(24);outcome24=b.alloc_bits(1)[0];b.hmr(retired24,outcome24);b.free(retired24)
        data=41-len(hret.RETIRE);assert b.num_allocated_qubits==data
        for j,k,debt in reversed(token.rows):
            if j in outcomes:
                if j in hret._SAT:hret.restore_sat(d,b,token,j,outcomes.pop(j))
                else:hret.restore(d,b,token,j,outcomes.pop(j))
                data+=1;assert b.num_allocated_qubits==data
            if j==12:
                assert not token.history and not outcomes and data==39
                rebuilt=b.alloc_qubits(1)[0];b.cx(v[11],rebuilt);b.cx(v[10],rebuilt);b.ccx(v[10],token.u[-1],rebuilt)
                token.history[12]=rebuilt;initial=list(token.initial_u);assert initial[13]==old;initial[13]=rebuilt;token.initial_u=tuple(initial)
                row12(b,token,debt)
                assert debt.consumed and not debt.measurements and tuple(token.u)==token.initial_u and not token.history
                before=snap(b);token.P=cleanup_missing_two(d,b,v,token.P,token.u);after=snap(b);change=delta(before,after)
                assert change==dict(toffoli_like='2',T='0',generic_rotations='0'),change
                assert token.P[0]is None and b.num_allocated_qubits==30
                assert all(row.consumed and not row.measurements for _,_,row in token.rows)
                ledger.update(notice=NOTICE,status='COMPLETE_THREE_ROW_CASCADE_V2_NATIVE_RESOURCE_GATE_AWAITING_PROOF',source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    phase_helper_path=str(helper_path),phase_helper_sha256=hashlib.sha256(helper_path.read_bytes()).hexdigest(),coupled_phase_helper_path=str(coupled_path),coupled_phase_helper_sha256=hashlib.sha256(coupled_path.read_bytes()).hexdigest(),cleanup_before=before,cleanup_after=after,cleanup_delta=change,
                    H12_rebuild_Toffolis='1',old_joint_scope_vs_qualified_Toffolis='109/2',new_joint_scope_Toffolis='207/4',saving_vs_qualified_Toffolis='11/4',all_original_debts_consumed=True)
                Path(os.environ['ROW13_ROW12_JOINT_LEDGER']).write_text(json.dumps(ledger,indent=2)+'\n')
                return list(token.P)
            if j==24:
                sign=token.u[0];target=token.u[1:];b.cx(v[0],sign)
                b.push_condition(outcome24);b.z(sign);b.pop_condition();b.free(outcome24)
                initial=list(token.initial_u);assert initial[1]==retired24;initial[1]=sign;token.initial_u=tuple(initial)
                assert 24 not in token.history and token.P[0]is None
                d._frame(b,sign,target);d._leading_offset(b,target,inverse=True)
                d.inverse_add(b,v[1:],target,debt,carry_in=v[0],dirty_wires=d._dirty(token))
                d._frame(b,sign,target);token.u=target+[sign]
            elif j==14:row14(b,token,debt);data-=1
            elif j==13:row13(b,token,debt);data-=1
            elif j<24:token._debt=debt;hret._feed_row(d,b,token,j)
            else:
                u=token.u;b.cx(v[0],u[0]);sign=u[0];target=u[k+1:]
                d._frame(b,sign,target);d._leading_offset(b,target,inverse=True);carry=v[k]
                if j in precision.UP_ROWS:carry=b.alloc_qubits(1)[0];b.x(carry)
                d.inverse_add(b,v[k+1:],target,debt,carry_in=carry,dirty_wires=d._dirty(token))
                if j in precision.UP_ROWS:b.x(carry);b.free(carry)
                d._frame(b,sign,target);token.u=u[1:]+u[:1]
            assert debt.consumed and not debt.measurements and b.num_allocated_qubits==data,(j,data,b.num_allocated_qubits)
        raise AssertionError('Last feed not reached')
    d.cleanup_divider=cleanup
