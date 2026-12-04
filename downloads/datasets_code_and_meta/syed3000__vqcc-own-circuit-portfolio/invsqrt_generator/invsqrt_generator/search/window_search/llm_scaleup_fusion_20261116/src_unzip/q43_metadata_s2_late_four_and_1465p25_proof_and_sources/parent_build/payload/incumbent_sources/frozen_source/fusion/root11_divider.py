# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Root-width-generalized consuming divider model and native resource ledger.

The native component includes the exact triangular initializer, 24 forward
and inverse rows, and initializer cleanup.  It has no phase endpoint or
whole-circuit accuracy claim.  Kept correction owners can be priced explicitly.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps


def coarse_word11(v,U,exponent,extra_k=0,extra_start=27,late_k_delta=0):
    v=np.asarray(v,dtype=np.int64);U=np.asarray(U,dtype=np.int64)
    d=4097+2*v;product=U&32767;r=2048-d
    phase=np.full(len(v),-((1<<37)-(1<<29)),dtype=np.int64)
    for j in range(9,36):
        sign=(r<0).astype(np.int64);phase-=sign<<(37-j)
        if j<=23:
            bit=(product>>(23-j))&1
            if j==9:bit=-bit
            raw=2*r+(2*sign-1)*d+bit
        elif j==24:raw=2*r+(2*sign-1)*d
        else:
            k=min(10,max(0,j-26)+extra_k) if extra_k and j>=extra_start else (j-26 if j>=28 else 0)
            k=max(0,min(10,k+late_k_delta))
            V=d//2
            A=((((V>>(k+1))+((V>>k)&1))<<(k+1))-(V&1)) if k else V
            u=(r-1)//2;raw=2*(2*u+sign+(2*sign-1)*A)+1
        nextu=((raw//2+4096)&8191)-4096;r=2*nextu+(raw&1)
    phase-=(r<0).astype(np.int64)*2;p=(phase-1)&((1<<37)-1)
    return ((p<<exponent)+(p>>(27-exponent)))&((1<<37)-1)


def native_build(width=11,extra_k=0,kept=0,cap=46,late_k_delta=0,last_row=35):
    variant,_,_=ps.ra.load_everything();variant.install();d=variant.old.divider;km=d.km
    from branch_prover import generated_text
    from fourier_resource_expectation import exact_expectation
    b=km.CircuitBuilder();b.set_max_qubits(cap)
    v=list(b.alloc_qubits(width));P=list(b.alloc_qubits(15));flags=list(b.alloc_qubits(4))
    extra=list(b.alloc_qubits(kept));u=list(b.alloc_qubits(width+2));initial_u=tuple(u)
    before=generated_text(b.finish_circuit())
    for i in range(4):
        item=d.LOCAL['low_cleanup'][i]
        env={f'v{j}':v[j] for j in range(i+1)}
        env.update(p12=P[12],p13=P[13],p14=P[14]);env.update({f'u{j}':u[j] for j in range(i)})
        d.cb.emit_xor(b,[env[name] for name in item['inputs']],u[i],d.plan_from_json(item['plan']))
    def aa(i):return (1,1<<i) if 0<=i<width else (0,0)
    def bb(i):return (1,0) if i in (0,width+1) else (1,1<<(i-1))
    for i in range(4,width+2):
        plan=d._compose(d.HIGH,[aa(i),bb(i),aa(i-2),aa(i-3),aa(i-1),(0,1<<width)],width+1)
        d.cb.emit_xor(b,list(v)+[u[i-1]],u[i],plan)
    variables=[v[0],v[1],P[12],u[0],u[1]]
    d._erase(b,P[13],variables,d.P13);d._erase(b,P[14],variables,d.P14);P[13]=P[14]=None
    token=d.DividerToken(v,P,flags+extra,u,initial_u)
    init=generated_text(b.finish_circuit())
    kernel=d.forward_add.__globals__
    def disposable(source,target,carry,erase):
        aa,bb,preserve=kernel['_inputs'](source,target,carry,False);incoming=carry;debts={}
        for pos,(x,y) in enumerate(zip(aa[:-2],bb[:-2])):
            frame=kernel['_compute_carry'](b,x,y,incoming,preserve=preserve);kernel['_sum_keep_carry'](b,frame)
            if pos==0:erase(incoming)
            else:
                m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[pos]=m
            incoming=frame.outgoing
        kernel['_finish_top'](b,aa,bb,incoming,preserve)
        m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[len(bb)-2]=m
        return kernel['CarryDebt'](debts,len(bb))
    assert last_row in (35,36)
    for j in range(12,last_row+1):
        u=token.u
        if j<=24:
            prev=token.P[24-j];cur=token.P[23-j] if j<24 else None
            sign=u[-1];target=u[:-1];carry=d._feed_carry(b,v,prev,cur,sign)
            d._frame(b,sign,target)
            debt=disposable(v[1:],target,carry,lambda value:d._feed_erase(b,value,v,prev,cur,sign))
            d._leading_offset(b,target);d._frame(b,sign,target)
            b.cx(v[0],prev);b.cx(sign,prev)
            if cur is not None:b.cx(cur,prev)
            token.u=[prev]+target;token.history[j]=sign;token.P[24-j]=None;k=0
        else:
            k=min(width-1,max(0,j-26)+extra_k) if extra_k and j>=27 else (j-26 if j>=28 else 0)
            k=max(0,min(width-1,k+late_k_delta))
            u=[u[-1]]+u[:-1];sign=u[0];target=u[k+1:]
            d._frame(b,sign,target);debt=d.forward_add(b,v[k+1:],target,carry_in=v[k])
            d._leading_offset(b,target);d._frame(b,sign,target);b.cx(v[0],u[0]);token.u=u
        token.rows.append((j,k,debt))
        assert b.num_allocated_qubits==2*width+19+kept
    f=b.finish_circuit();ft=generated_text(f)
    for j,k,debt in reversed(token.rows):
        u=token.u
        if j<=24:
            low=u[0];target=u[1:];sign=token.history[j];cur=token.P[23-j] if j<24 else None
            carry=d._feed_carry(b,v,low,cur,sign)
            d._frame(b,sign,target);d._leading_offset(b,target,inverse=True)
            def erase(value):d._feed_erase(b,value,v,low,cur,sign)
            def regenerate():return d._feed_carry(b,v,low,cur,sign)
            released=d.inverse_add(b,v[1:],target,debt,carry_in=carry,
                dirty_wires=d._dirty(token),carry_lifecycle=(erase,regenerate))
            d._frame(b,sign,target)
            if not released:erase(carry)
            if cur is not None:b.cx(cur,low)
            b.cx(sign,low);b.cx(v[0],low)
            token.P[24-j]=low;token.u=target+[sign];del token.history[j]
        else:
            b.cx(v[0],u[0]);sign=u[0];target=u[k+1:]
            d._frame(b,sign,target);d._leading_offset(b,target,inverse=True)
            d.inverse_add(b,v[k+1:],target,debt,carry_in=v[k],dirty_wires=d._dirty(token))
            d._frame(b,sign,target);token.u=u[1:]+u[:1]
        assert debt.consumed and not debt.measurements
    inverse_rows=generated_text(b.finish_circuit())
    assert tuple(token.u)==initial_u and not token.history
    u=token.u;P=token.P;P[13],P[14]=list(b.alloc_qubits(2));variables=[v[0],v[1],P[12],u[0],u[1]]
    d.cb.emit_xor(b,variables,P[13],d.P13);d.cb.emit_xor(b,variables,P[14],d.P14)
    for i in reversed(range(4,width+2)):
        plan=d._compose(d.HIGH,[aa(i),bb(i),aa(i-2),aa(i-3),aa(i-1),(0,1<<width)],width+1)
        d._erase(b,u[i],list(v)+[u[i-1]],plan)
    for i in reversed(range(4)):
        item=d.LOCAL['low_cleanup'][i];env={f'v{j}':v[j] for j in range(i+1)}
        env.update(p12=P[12],p13=P[13],p14=P[14]);env.update({f'u{j}':u[j] for j in range(i)})
        d._erase(b,u[i],[env[name] for name in item['inputs']],d.plan_from_json(item['plan']))
    p=b.finish_circuit();pt=generated_text(p);assert b.num_allocated_qubits==width+19+kept
    def cost(text):return exact_expectation(text)['mean_numeric']['toffoli_like']
    report=dict(width=width,extra_k=extra_k,late_k_delta=late_k_delta,last_row=last_row,kept_owners=kept,Q=p.num_qubits,
                entry_owners=width+19+kept,row_owners=2*width+19+kept,
                initializer=cost(init)-cost(before),forward_rows=cost(ft)-cost(init),
                inverse_rows=cost(inverse_rows)-cost(ft),initializer_cleanup=cost(pt)-cost(inverse_rows),
                total=cost(pt),full_expectation=exact_expectation(pt))
    return f,p,ft,pt,report


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--width',type=int,default=11);ap.add_argument('--extra-k',type=int,default=0)
    ap.add_argument('--kept',type=int,default=0);ap.add_argument('--cap',type=int,default=46)
    ap.add_argument('--late-k-delta',type=int,default=0)
    ap.add_argument('--last-row',type=int,choices=(35,36),default=35)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    f,p,ft,pt,report=native_build(a.width,a.extra_k,a.kept,a.cap,a.late_k_delta,a.last_row)
    f.to_file(str(a.out/'forward.kmb'),format='kmb');p.to_file(str(a.out/'roundtrip.kmb'),format='kmb')
    (a.out/'forward.kmx').write_text(ft);(a.out/'roundtrip.kmx').write_text(pt)
    report.update(status='NATIVE_ROOT_WIDTH_DIVIDER_LEDGER_NO_ENDPOINT_NO_CANDIDATE',
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),official_salt_panels_run=0)
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
